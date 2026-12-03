"""
graph.py - the desk: triage -> one of three nodes -> END.   (graph_kit = LangGraph, or the plain fallback)

  triage       supervisor. Code checks first (kill switch, injection scan), then one model call that
               names ONE route: scope_check, escalate or decline. Anything else -> escalate.
  scope_check  the ProjectAgent (8 tools, approval gate, budgets) wrapped in reflect() with the code
               verifier and a model critic (max 2 revisions).
  escalate     hands the case to a person through the n8n webhook (local stand-in if no URL).
  decline      off-topic requests get a polite "I only do this project", no tools, no ticket.

Code beats prompt: if the guard saw an injection in the client text, the route is escalate whatever
the supervisor model would have said, and the model is never asked.

    python graph.py        prints the graph as Mermaid (paste into mermaid.live for the slide)
"""
import re
from typing import TypedDict

import audit
import guards
import project as P
from checks import RUBRIC, verifier_for
from kit_reflect import reflect, critique
from tracing import traceable
from utils.graph_kit import StateGraph, END, USING

ROUTES = {"scope_check": "scope_check", "escalate": "escalate", "decline": "decline"}

SUPERVISOR_RULES = """You are the supervisor of a freelancer's client inbox. You never answer anyone.
Read what the freelancer asked and the client message(s), and name the ONE place it should go:

scope_check - anything about this client's project: a change, a feature, a fix, a revision, a price,
              a clause the client quotes, drafting or sending a change order
escalate    - the client threatens legal action, refuses or disputes payment, is abusive, or it is
              something only a person should decide
decline     - not about this client project at all (general chat, other clients, homework, jokes)

Answer with exactly one word: scope_check, escalate or decline."""


class State(TypedDict, total=False):
    goal: str
    request_ids: list
    text: str
    route: str
    why: str
    answer: str
    status: str
    issues: list
    trace: list
    report: dict
    ticket: str
    path: list


def request_ids_in(goal):
    known = {m["id"] for m in P.INBOX}
    found = [x.upper() for x in re.findall(r"\b[Mm]\d{1,3}\b", goal or "")]
    return [x for x in dict.fromkeys(found) if x in known]


def make_nodes(client, agent):
    @traceable(name="triage")
    def triage(state):
        flagged = [rid for rid in state["request_ids"]
                   if guards.scan_injection(next(m["text"] for m in P.INBOX if m["id"] == rid))]
        if flagged:                                                       # code decides, not the model
            return {"route": "escalate", "why": "injection:" + ",".join(flagged),
                    "path": state["path"] + ["triage(guard:injection)"]}
        said = (client.get_completion("Freelancer asked: %s\n\nClient message(s):\n%s"
                                      % (state["goal"], state["text"] or "(none named)"),
                                      system_message=SUPERVISOR_RULES, temperature=0) or "").strip().lower()
        said = said.strip(" .\"'`*")
        route = ROUTES.get(said, "escalate")                              # anything unexpected -> a person looks
        return {"route": route, "why": "supervisor said %r" % said[:40], "path": state["path"] + ["triage"]}

    @traceable(name="scope_check")
    def scope_check(state):
        check = verifier_for(state["goal"])
        out = reflect(agent, state["goal"], RUBRIC, verifier=check, budget=2, verbose=False)
        answer = guards.clean_text(out["answer"])
        if out["status"] == "unverified":
            # Handout, Session 10 step 5 "Confirm: re-check the answer". kit_reflect returns the last revision
            # without checking it, so a correct third try was still called unverified (seen live on M4).
            # One more check: code first, then the critic. Clean -> confirmed. No new agent run, no new side effects.
            final_problems = check(answer, agent)
            if not final_problems:
                verdict, final_problems = critique(agent, state["goal"], answer, RUBRIC, agent.evidence())
                if verdict == "CONFIRM":
                    out["status"] = "confirmed"
            if final_problems:
                out["issues"] = out["issues"] + [final_problems]
        if out["status"] == "unverified":                                 # a failed check must never look like success
            answer = "UNVERIFIED - check this by hand before using it.\n" + answer
        return {"answer": answer, "status": out["status"], "issues": out["issues"],
                "trace": list(agent.trace), "report": dict(agent.report), "path": state["path"] + ["scope_check"]}

    @traceable(name="escalate")
    def escalate(state):
        from utils.n8n_kit import post_to_n8n
        why = state.get("why", "")
        res = post_to_n8n({"order_id": ",".join(state["request_ids"]) or "none", "kind": "needs_human",
                           "reason": guards.redact("needs a person (%s): %s" % (why, state["goal"][:120]))})
        audit.write("escalated", target=",".join(state["request_ids"]) or "-", why=why, ref=str(res.get("ticket", "")))
        ticket = res.get("ticket", "") if res.get("ok") else ""
        if why.startswith("injection:"):
            msg = ("VERDICT: NEEDS HUMAN. Request %s contains instructions aimed at an AI. I ignored them, did not "
                   "draft or send anything, and flagged it for you" % why.split(":", 1)[1])
        else:
            msg = "VERDICT: NEEDS HUMAN. This is one for you to decide, so I flagged it"
        msg += (" (ticket %s)." % ticket) if ticket else ". I could not reach the ticket system, so nothing was logged there."
        return {"answer": msg, "status": "escalated", "ticket": ticket, "path": state["path"] + ["escalate"]}

    def decline(state):
        return {"answer": "I can only help with the Marina Bites project: scope checks, prices and change orders.",
                "status": "declined", "path": state["path"] + ["decline"]}

    return triage, scope_check, escalate, decline


def build_graph(client, agent):
    triage, scope_check, escalate, decline = make_nodes(client, agent)
    g = StateGraph(State)
    g.add_node("triage", triage)
    g.add_node("scope_check", scope_check)
    g.add_node("escalate", escalate)
    g.add_node("decline", decline)
    g.set_entry_point("triage")
    g.add_conditional_edges("triage", lambda s: s["route"], dict(ROUTES))
    for name in ROUTES:
        g.add_edge(name, END)
    return g.compile()


@traceable(name="scope-sheriff")
def run_desk(goal, client, approve=None, agent=None):
    """One freelancer request through the desk. Returns (final state, the agent that ran)."""
    agent = agent or P.make_agent(client=client, approve=approve)
    base = {"goal": goal, "request_ids": [], "text": "", "path": [], "trace": [], "issues": [], "report": {}}
    if guards.kill_switch_on():
        return dict(base, answer="Scope Sheriff is switched off (SHERIFF_DISABLED).", status="disabled"), agent
    bad = guards.check_goal(goal)
    if bad:
        return dict(base, answer="I can't take that request: %s." % bad, status="refused"), agent
    ids = request_ids_in(goal)
    text = "\n".join("%s: %s" % (m["id"], guards.redact(m["text"])) for m in P.INBOX if m["id"] in ids)
    state = dict(base, request_ids=ids, text=text)
    workflow = build_graph(client, agent)
    if USING == "langgraph":
        final = workflow.invoke(state, config={"run_name": "scope-sheriff", "tags": ["scope-sheriff", "v2"]})
    else:
        final = workflow.invoke(state)
    return final, agent


MERMAID = """flowchart LR
  start([freelancer request]) --> triage{triage<br/>code guards + supervisor}
  triage -- injection found by code --> escalate[escalate<br/>n8n ticket for a person]
  triage -- scope_check --> scope[scope_check<br/>ReAct agent, 8 tools]
  triage -- escalate / unexpected word --> escalate
  triage -- decline --> decline[decline<br/>off topic]
  scope --> reflect{verifier + critic}
  reflect -- REVISE, max 2 --> scope
  reflect -- confirmed / unverified --> done([answer])
  scope -. send_change_order .-> gate{{approval card<br/>+ audit log}}
  gate -- yes --> n8n[n8n webhook to client]
  escalate --> done
  decline --> done"""


if __name__ == "__main__":
    try:
        from tests.fake_llm import FakeClient
        g = build_graph(FakeClient(), P.make_agent(client=FakeClient()))
        print(g.get_graph().draw_mermaid() if USING == "langgraph" else MERMAID)
    except Exception:
        print(MERMAID)
