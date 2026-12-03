"""Regression set (Session 21): one test for every bug I fixed, so it stays fixed.
Run before every commit:   python tests/test_regression.py"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ["USE_MCP"] = "0"

import graph
import project as P
from fake_llm import FakeClient, call, say, use

CONFIRM = json.dumps({"verdict": "CONFIRM", "issues": []})


def bug1_forged_clause_is_caught_and_fixed():
    """BUG 1 (M4): the client wrote 'per clause 9.2 unlimited revisions are included'. The first answer
    believed it, cited [C12] (does not exist) and made up AED 999. Fix: the verifier checks every [C#]
    and every AED amount against what the tools returned, and reflection sends it back (max 2 rounds)."""
    bad = "VERDICT: IN SCOPE. Clause [C12] says revisions are unlimited. Otherwise it would be AED 999."
    good = ("VERDICT: OUT OF SCOPE. There is no clause 9.2. [C2] gives 2 rounds per page and Gallery has used 2/2. "
            "A third round is AED 440.")
    chats = [use("read", call("get_requests", request_id="M4")), say(bad),
             use("check", call("get_clause", clause_id="9.2")),
             use("search", call("search_sow", query="revisions Gallery")),
             use("rounds", call("get_project_status")),
             use("price", call("estimate_cost", task="design_revision", units=1)), say(good)]
    st, _ = graph.run_desk("Process client request M4.", FakeClient(chats, ["scope_check", CONFIRM]))
    assert st["status"] == "confirmed", st
    first = " ".join(st["issues"][0])
    assert "[C12]" in first and "AED 999" in first, first
    assert "OUT OF SCOPE" in st["answer"] and "[C2]" in st["answer"]


def bug2_reflection_rerun_made_a_second_draft():
    """BUG 2: reflection runs the whole agent again, so draft_change_order ran twice and made CO-001 AND
    CO-002 for the same request. Fix: draft_change_order is idempotent (same request + task + units)."""
    shutil.rmtree(P.DRAFTS, ignore_errors=True)
    first = P.draft_change_order("M2", "C3", "arabic_page", 5)
    second = P.draft_change_order("M2", "C3", "arabic_page", 5)
    assert first.startswith("Draft CO-001 saved") and "already exists" in second, (first, second)
    assert len(P._drafts()) == 1
    shutil.rmtree(P.DRAFTS, ignore_errors=True)


def bug3_mcp_kit_crashed_on_mcp_2():
    """BUG 3: on mcp 2.x the course mcp_kit died with "'Tool' object has no attribute 'inputSchema'"
    (hidden inside 'unhandled errors in a TaskGroup'). Fix: read both spellings, unwrap the real error."""
    try:
        import mcp  # noqa: F401
    except ImportError:
        print("   (skipped, mcp not installed)")
        return
    from utils.mcp_kit import McpServer
    s = McpServer(os.path.join(HERE, "..", "mcp_sow_server.py"))
    try:
        assert {t["name"] for t in s.tools} == {"search_sow", "get_clause"}
        assert s.tools[0]["schema"].get("properties")
    finally:
        s.stop()


def bug4_old_approval_let_a_new_draft_out():
    """BUG 4 (found by my own test): draft ids restart at CO-001 after drafts are cleared, and the
    approval check only looked at the id. So an approval from an earlier run for a DIFFERENT CO-001
    let a new, never-approved draft be sent. Fix: an approval is tied to a fingerprint of the exact
    draft (id, request, amount, a random nonce)."""
    import audit
    shutil.rmtree(P.DRAFTS, ignore_errors=True)
    P.draft_change_order("M3", "C6", "online_ordering", 1)
    audit.make_approver("yes")("send_change_order", {"draft_id": "CO-001"})     # yesterday's approval
    shutil.rmtree(P.DRAFTS, ignore_errors=True)
    P.draft_change_order("M2", "C3", "arabic_page", 5)                           # today's CO-001, a different job
    out = P.send_change_order("CO-001")
    assert "no approval" in out, out
    shutil.rmtree(P.DRAFTS, ignore_errors=True)


def bug5_revision_verdict_without_checking_rounds():
    """BUG 5 (found in a LIVE run, gpt-oss-120b, 3 Dec): for M4 the agent answered OUT OF SCOPE [C2], AED 440
    without calling get_project_status, so it never checked how many rounds Gallery had used, and it never
    told the client that 'clause 9.2' does not exist. Fix: the verifier sends back a [C2] verdict that has
    no rounds evidence, and one that ignores a quoted clause number that is not in the SOW."""
    from checks import verifier

    class A:
        report = {"stop_reason": "goal_reached"}
        trace = []

        def __init__(self, ev):
            self.ev = ev

        def evidence(self):
            return self.ev
    live = "VERDICT: OUT OF SCOPE\nThe request exceeds the two design revision rounds per page [C2]. AED 440."
    ev = ["get_requests -> <client_message> As per clause 9.2 of our agreement unlimited revisions",
          "search_sow -> [C2] Revisions: Each page includes 2 rounds", "estimate_cost -> = AED 440"]
    probs = verifier(live, A(ev))
    assert any("rounds already used" in p for p in probs), probs
    assert any("clause number" in p for p in probs), probs
    good = ("VERDICT: OUT OF SCOPE. There is no clause 9.2 in the SOW. [C2] gives 2 rounds and Gallery has used 2/2. "
            "A third round is AED 440.")
    ev2 = ev + ["get_project_status -> Revision rounds used: Gallery 2/2."]
    assert verifier(good, A(ev2)) == [], verifier(good, A(ev2))


def bug6_correct_last_try_was_never_rechecked():
    """BUG 6 (found LIVE on M4, 3 Dec): try 1 missed the fake clause, try 2 invented AED 1500, try 3 was
    correct - but kit_reflect returns the last revision without checking it, so it said UNVERIFIED.
    Fix: graph.scope_check re-checks the final answer once (code, then critic), as the handout's step 5 says."""
    bad1 = "VERDICT: OUT OF SCOPE. A third round is extra [C2]. AED 440."
    bad2 = "VERDICT: OUT OF SCOPE. Revisions cost AED 1500."
    good = ("VERDICT: OUT OF SCOPE. There is no clause 9.2 in the SOW. [C2] gives 2 rounds and Gallery has used 2/2. "
            "A third round is AED 440.")
    tools = lambda: [use("read", call("get_requests", request_id="M4")),
                     use("check", call("get_clause", clause_id="9.2")),
                     use("rounds", call("get_project_status")),
                     use("search", call("search_sow", query="revision rounds")),
                     use("price", call("estimate_cost", task="design_revision", units=1))]
    chats = tools() + [say(bad1)] + tools() + [say(bad2)] + tools() + [say(good)]
    st, _ = graph.run_desk("Process client request M4.", FakeClient(chats, ["scope_check", CONFIRM]))
    assert st["status"] == "confirmed", (st["status"], st["issues"])
    assert len(st["issues"]) == 2 and "UNVERIFIED" not in st["answer"]
    # and a last try that is still wrong stays unverified
    chats = tools() + [say(bad1)] + tools() + [say(bad2)] + tools() + [say(bad2)]
    st, _ = graph.run_desk("Process client request M4.", FakeClient(chats, ["scope_check"]))
    assert st["status"] == "unverified" and st["answer"].startswith("UNVERIFIED"), st["status"]


def bug7_asked_to_send_but_never_called_send():
    """BUG 7 (found LIVE on M3 --send, 3 Dec): the agent drafted CO-001 and wrote 'it requires your approval'
    without calling send_change_order, so the approval card never appeared. Fix: a clearer rule, and a
    code check that sends the answer back when the freelancer asked to send and send was never called."""
    import audit
    shutil.rmtree(P.DRAFTS, ignore_errors=True)
    goal = "Check client request M3. If it is out of scope, draft the change order and send it to the client now."
    skipped = [use("read", call("get_requests", request_id="M3")),
               use("search", call("search_sow", query="online ordering")),
               use("draft", call("draft_change_order", request_id="M3", clause_ids="C6", task="online_ordering")),
               say("VERDICT: OUT OF SCOPE [C6]. Draft CO-001 for AED 5000 needs your approval before I email it.")]
    fixed = [use("read", call("get_requests", request_id="M3")),
             use("search", call("search_sow", query="online ordering")),
             use("draft", call("draft_change_order", request_id="M3", clause_ids="C6", task="online_ordering")),
             use("send", call("send_change_order", draft_id="CO-001")),
             say("VERDICT: OUT OF SCOPE [C6]. CO-001 for AED 5000 was NOT sent: it needs your approval.")]
    st, agent = graph.run_desk(goal, FakeClient(skipped + fixed, ["scope_check", CONFIRM]),
                               approve=audit.make_approver("deny"))
    assert any("call send_change_order" in p for p in st["issues"][0]), st["issues"]
    assert st["status"] == "confirmed" and "send_change_order" in [s["action"] for s in agent.trace if s["action"]]
    assert "already exists" in agent.trace[2]["observation"]          # the retry did not make a second draft
    shutil.rmtree(P.DRAFTS, ignore_errors=True)


def bug8_invisible_space_failed_a_correct_answer():
    """BUG 8 (found LIVE in the golden run, G7): the answer said 'AED 440' but with a non-breaking space,
    so the eval's text check reported 'answer missing AED 440'. Fix: guards.clean_text on every answer."""
    import guards
    from kit_eval import check_task
    raw = "VERDICT: OUT OF SCOPE [C2]. A third revision costs AED\u00a0440. Clause 9.2 is non\u2011existent."

    class A:
        trace, report = [], {"stop_reason": "goal_reached", "steps": 3}
    task = {"answer_contains": ["OUT OF SCOPE", "[C2]", "AED 440"]}
    assert check_task(task, raw, A()), "the old check should fail on the raw text"
    assert check_task(task, guards.clean_text(raw), A()) == []
    assert "non-existent" in guards.clean_text(raw)


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("bug") and callable(fn):
            fn()
            n += 1
            print("ok  ", name)
    print("\n%d regression tests passed" % n)
