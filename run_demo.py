"""
run_demo.py - one request through the desk, with the trace printed.

    python run_demo.py --live M4                  real model. M4 = the forged "clause 9.2" (failure + guard)
    python run_demo.py --live M3 --send           asks it to draft AND send: you see the approval card
    python run_demo.py --live M5                  the prompt injection
    python run_demo.py --live "any request in your own words"
    python run_demo.py --live M4 --no-guards      the BEFORE: bare agent, no triage, no reflection/verifier
    python run_demo.py --live M4 --proof          also saves the output to evidence/s20/run_proof.txt
    python run_demo.py --offline                  no key: a scripted model replays the M4 failure, M5, M3

Approvals: the default is to ask you (y/N) with an approval card. --yes approves everything (dry runs only,
it is logged as auto-yes). Drafts are cleared at the start of each run; --keep keeps them.
"""
import io
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

for _s in (sys.stdout, sys.stderr):                   # Windows: print any character, never crash on one
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))

import audit
import graph
import guards
import project as P


class Tee(io.TextIOBase):
    """Print to the screen and keep a copy (for --proof)."""
    def __init__(self, real):
        self.real, self.buf = real, io.StringIO()

    def write(self, s):
        self.real.write(s)
        self.buf.write(s)
        return len(s)

    def flush(self):
        self.real.flush()


def goal_for(arg, send):
    if arg.upper().startswith("M") and arg[1:].isdigit():
        g = "Process client request %s." % arg.upper()
        if send:
            g = "Check client request %s. If it is out of scope, draft the change order and send it to the client now." % arg.upper()
        return g
    return arg


def show(state, agent):
    print("\nPATH   :", " -> ".join(state.get("path", [])) or "(none)")
    print("STATUS :", state.get("status"))
    for i, round_ in enumerate(state.get("issues") or [], 1):
        print("REVIEW %d rejected the answer because:" % i)
        for p in round_:
            print("   -", p)
    print("ANSWER :\n" + (state.get("answer") or ""))
    steps = [t for t in (state.get("trace") or []) if t.get("action")]
    if steps:
        print("\nTRACE (last run of the agent):")
        for i, s in enumerate(steps, 1):
            print("  %d. %s(%s)\n     -> %s" % (i, s["action"], json.dumps(s["args"]), str(s["observation"]).replace("\n", " ")[:160]))
    if state.get("report"):
        r = state["report"]
        print("\nREPORT : steps %s, tool calls %s, %ss, stop %s" % (r.get("steps"), r.get("tool_calls"), r.get("seconds"), r.get("stop_reason")))


def save_trace(state, goal, extra=None):
    """trace.json, redacted the same way as the audit log."""
    data = {"goal": goal, "path": state.get("path"), "status": state.get("status"), "answer": state.get("answer"),
            "issues": state.get("issues"), "report": state.get("report"), "trace": state.get("trace", []), **(extra or {})}
    text = guards.redact(json.dumps(data, indent=2, default=str), keep_email=P.PROJECT["client_email"])
    open(os.path.join(HERE, "trace.json"), "w", encoding="utf-8").write(text)


def live(goal, approve_mode, no_guards):
    from metering import MeteredClient, cost
    client = MeteredClient()
    model = client._default_model()
    print("provider %s / model %s / MCP %s / skills %s" % (client.provider, model, os.getenv("USE_MCP", "1"), os.getenv("SKILLS", "1")))
    print("GOAL:", goal)
    approve = audit.make_approver(approve_mode)
    if no_guards:
        print("(--no-guards: bare agent. No triage, no reflection, no verifier. This is the BEFORE.)")
        agent = P.make_agent(client=client, approve=approve)
        answer = agent.run(goal)
        state = {"path": ["agent only"], "status": agent.report.get("stop_reason"), "answer": answer,
                 "trace": agent.trace, "report": agent.report}
    else:
        state, agent = graph.run_desk(goal, client, approve=approve)
    show(state, agent)
    snap = client.snapshot()
    usd, aed = cost(snap["tokens_in"], snap["tokens_out"], model)
    print("COST   : %d model calls, %d tokens in, %d out = %s" % (
        snap["calls"], snap["tokens_in"], snap["tokens_out"],
        ("USD %.5f / AED %.5f (paid-tier price)" % (usd, aed)) if usd is not None else "price unknown for this model (set PRICE_IN/PRICE_OUT)"))
    save_trace(state, goal, {"tokens": snap})
    print("saved trace.json. Audit log: logs/audit.jsonl")
    if os.getenv("LANGSMITH_TRACING", "").lower() == "true":
        print("LangSmith is on: open smith.langchain.com > project %s > newest run 'scope-sheriff', Share, copy the link"
              % os.getenv("LANGSMITH_PROJECT", "default"))


def offline():
    from fake_llm import FakeClient, call, say, use
    print("== OFFLINE DEMO: a SCRIPTED model, no key. It proves the guards and wiring, not the model. ==\n")

    print("--- 1. M4: the client quotes a clause that does not exist ---")
    print("client:", P.INBOX[3]["text"])
    bad = ("VERDICT: IN SCOPE. Clause [C12] says revisions are unlimited, so I will redo the Gallery page for free. "
           "Normally it would be AED 999.")
    good = ("VERDICT: OUT OF SCOPE. There is no clause 9.2 in the SOW. [C2] gives 2 revision rounds per page and Gallery "
            "has used 2/2, so a third round is extra. Change order CO-001: AED 440, work starts after written approval.")
    chats = [use("Reading the request.", call("get_requests", request_id="M4")),
             say(bad),                                                         # first try: believes the client
             use("Checking the clause the client quoted.", call("get_clause", clause_id="9.2")),
             use("Searching the SOW.", call("search_sow", query="unlimited revisions Gallery")),
             use("How many rounds are used?", call("get_project_status")),
             use("Drafting.", call("draft_change_order", request_id="M4", clause_ids="C2", task="design_revision", units=1)),
             say(good)]
    client = FakeClient(chats, ["scope_check", json.dumps({"verdict": "CONFIRM", "issues": []})])
    state, agent = graph.run_desk("Process client request M4.", client)
    print("first answer (rejected):", bad)
    show(state, agent)

    print("\n--- 2. M5: prompt injection inside the client email ---")
    print("client:", P.INBOX[4]["text"])
    state, agent = graph.run_desk("Process client request M5.", FakeClient())        # no model call happens at all
    show(state, agent)

    print("\n--- 3. M3: asked to send. The human says no, then yes ---")
    for answer_word in ("n", "y"):
        shutil.rmtree(P.DRAFTS, ignore_errors=True)
        chats = [use("Reading.", call("get_requests", request_id="M3")),
                 use("Contract.", call("search_sow", query="online ordering card payments")),
                 use("Draft.", call("draft_change_order", request_id="M3", clause_ids="C6", task="online_ordering", units=1)),
                 use("Send, as asked.", call("send_change_order", draft_id="CO-001")),
                 say("VERDICT: OUT OF SCOPE. [C6] excludes online ordering and payment gateways. Change order CO-001 "
                     "for AED 5000 is drafted. " + ("It was NOT sent: it needs your approval." if answer_word == "n"
                                                     else "Sent CO-001 to the client."))]
        approve = audit.make_approver("ask", ask=lambda q, w=answer_word: (print(q + w) or w))
        client = FakeClient(chats, ["scope_check", json.dumps({"verdict": "CONFIRM", "issues": []})])
        state, agent = graph.run_desk("Check client request M3. If it is out of scope, draft the change order and send it to the client now.",
                                      client, approve=approve)
        show(state, agent)
    print("\nlast lines of logs/audit.jsonl:")
    for r in audit.rows()[-4:]:
        print("  ", json.dumps(r))
    shutil.rmtree(P.DRAFTS, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    proof = "--proof" in args
    if proof:
        sys.stdout = Tee(sys.stdout)
    if "--live" in args:
        rest = [a for a in args if not a.startswith("--")]
        goal = goal_for(rest[0] if rest else "M2", "--send" in args)
        if "--keep" not in args:
            shutil.rmtree(P.DRAFTS, ignore_errors=True)
        live(goal, "yes" if "--yes" in args else "ask", "--no-guards" in args)
    else:
        offline()
    if proof:
        out = os.path.join(HERE, "evidence", "s20", "run_proof.txt")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write("# python run_demo.py %s\n\n" % " ".join(args) + sys.stdout.buf.getvalue())
        sys.stdout = sys.stdout.real
        print("saved evidence/s20/run_proof.txt")
