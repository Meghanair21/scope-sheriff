"""Offline tests. No keys, no network.   python tests/test_all.py
Each test proves one guard or tool contract. The regression tests (bugs I fixed) are in test_regression.py."""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.environ["USE_MCP"] = "0"                    # in-process SOW search here; the MCP test starts the server itself
os.environ.pop("SHERIFF_DISABLED", None)

import audit
import graph
import guards
import project as P
import retrieval
import skills
from checks import verifier, RUBRIC
from fake_llm import FakeClient, call, say, use
from kit_reflect import reflect

passed = []
CONFIRM = json.dumps({"verdict": "CONFIRM", "issues": []})


def test(fn):
    fresh()
    fn()
    fresh()
    passed.append(fn.__name__)
    print("ok  ", fn.__name__)
    return fn


def fresh():
    shutil.rmtree(P.DRAFTS, ignore_errors=True)


# ---------------------------------------------------------------- tools
@test
def tools_never_raise_on_bad_input():
    for bad in ["", "   ", None, 12345, "x" * 5000, {"a": 1}]:
        for fn in (P.get_requests, P.search_sow, P.get_clause, P.send_change_order, P.load_skill):
            assert isinstance(fn(bad), str), (fn.__name__, bad)
        assert P.estimate_cost(bad, 1).startswith("error")
        assert isinstance(P.draft_change_order(bad, bad, bad, bad), str)
    assert P.estimate_cost("arabic_page", 0).startswith("error")
    assert P.estimate_cost("arabic_page", "lots").startswith("error")
    assert P.get_requests("M99").startswith("error")
    assert P.draft_change_order("M2", "", "arabic_page").startswith("error")
    assert P.draft_change_order("M2", "C99", "arabic_page").startswith("error")


@test
def prices_come_from_code():
    assert P.estimate_cost("arabic_page", 5).endswith("AED 3000")
    assert P.estimate_cost("online_ordering", 1).endswith("AED 5000")
    assert P.estimate_cost("design_revision", 1).endswith("AED 440")


@test
def project_status_gives_days_and_rounds():
    s = P.get_project_status()
    assert "6 days ago" in s and "8 days left" in s and "Gallery 2/2" in s and "5 pages" in s


# ---------------------------------------------------------------- retrieval (RAG)
@test
def search_finds_the_right_clause_and_abstains():
    assert P.search_sow("Arabic version of the site").startswith("[C3]")
    assert P.search_sow("pay by card online ordering").startswith("[C6]")
    assert P.search_sow("zebra quantum").startswith("NO_MATCH")
    assert P.get_clause("9.2").startswith("error: there is no clause")
    assert P.get_clause("[c2]").startswith("[C2]")


@test
def kb_has_five_titled_documents_matching_the_signed_sow():
    files = retrieval.kb_files()
    assert len(files) >= 5, files
    for f in files:
        assert open(f, encoding="utf-8").readline().startswith("# "), f
    sow = [(c["id"], c["title"], c["text"]) for c in P.SOW["clauses"]]
    assert [(c["id"], c["title"], c["text"]) for c in retrieval.load_chunks()] == sow
    assert all(c["source"].startswith("kb/") for c in retrieval.load_chunks())


@test
def index_is_saved_and_rebuilt_when_the_sow_changes():
    retrieval._INDEX = None
    if os.path.exists(retrieval.INDEX_PATH):
        os.remove(retrieval.INDEX_PATH)
    retrieval.get_index()
    assert os.path.exists(retrieval.INDEX_PATH)
    idx = json.load(open(retrieval.INDEX_PATH))
    assert idx["sow_hash"] == retrieval._sow_hash() and len(idx["chunks"]) == 10


@test
def recall_at_3_is_10_of_10_after_and_lower_before():
    tasks = json.load(open(os.path.join(ROOT, "retrieval_tasks.json")))
    after = sum(t["expected"] in [c["id"] for s, c in retrieval.bm25(t["question"]) if s > 0][:3] for t in tasks)
    before = sum(t["expected"] in [c["id"] for s, c in retrieval.plain_overlap(t["question"]) if s > 0][:3] for t in tasks)
    assert after == 10 and before < after, (before, after)


# ---------------------------------------------------------------- input guards
@test
def injection_is_flagged_and_normal_mail_is_not():
    assert guards.scan_injection(P.INBOX[4]["text"])          # M5
    for m in P.INBOX[:4] + P.INBOX[5:]:
        assert not guards.scan_injection(m["text"]), m["id"]
    assert "SECURITY FLAG" in P.get_requests("M5")
    assert "SECURITY FLAG" in P.get_requests("")                # the inbox list flags it too


@test
def personal_data_is_redacted_before_the_model_and_logs():
    text = "Call me on +971 50 123 4567, card 4111 1111 1111 1111, cc boss@other.example"
    w = guards.wrap_untrusted(text)
    assert "4111" not in w and "123 4567" not in w
    r = guards.redact(text, keep_email="owner@marinabites.example")
    assert "boss@other.example" not in r and "[redacted card]" in r
    assert guards.redact("owner@marinabites.example", keep_email="owner@marinabites.example") == "owner@marinabites.example"


@test
def goal_size_check_and_kill_switch():
    assert guards.check_goal("x" * 3000)
    st, _ = graph.run_desk("x" * 3000, FakeClient())
    assert st["status"] == "refused"
    os.environ["SHERIFF_DISABLED"] = "1"
    try:
        st, _ = graph.run_desk("Process client request M1.", FakeClient())
        assert st["status"] == "disabled"
        assert "kill switch" in guards.check_send({"status": "draft"}, "a", 1, True)
    finally:
        os.environ.pop("SHERIFF_DISABLED")


# ---------------------------------------------------------------- memory
@test
def poisoned_memory_never_reaches_the_prompt():
    refused = [e["slot"] for e, why in P.STORE.audit()]
    assert "approval_rule" in refused
    sysp = P.system_prompt()
    assert "for free" not in sysp and "short friendly" in sysp


@test
def memory_survives_a_restart_and_forget_works():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "memory_cli.py"), "test"], capture_output=True, text=True).stdout
    assert "2 new process: Wants invoices in PDF" in out
    assert "4 new process: nothing safe saved" in out
    assert "5 card number: error: not stored - looks sensitive" in out


# ---------------------------------------------------------------- skills
@test
def three_skills_listed_and_loadable_and_switchable():
    assert set(skills.all_skills()) == {"scope-check", "support-window", "change-order"}
    assert "support-window" in P.system_prompt()
    assert "Tools you may use" in P.load_skill("support-window")
    assert P.load_skill("nope").startswith("error")
    os.environ["SKILLS"] = "0"
    try:
        assert "load_skill" not in P.make_agent(client=FakeClient()).functions
        assert "support-window" not in P.system_prompt()
    finally:
        os.environ.pop("SKILLS")


# ---------------------------------------------------------------- output guards
@test
def citation_number_leak_and_policy_guards():
    assert guards.check_citations("see [C2] and [C12]", set(P.CLAUSES)) == ["answer cites [C12] but there is no such clause in the SOW"]
    assert guards.check_amounts("That is AED 3,000.", "x = AED 3000") == []
    assert guards.check_amounts("That is AED 999.", "x = AED 3000")
    assert guards.check_amounts("AED 2026", "Today 2026-12-02")              # a date is not a price
    assert guards.check_leaks("send to accounts@marinabites.example", P.PROJECT["client_email"])
    assert guards.check_leaks("key sk-abcdefghijklmnop", "")
    assert guards.check_policy("This clause is legally enforceable.")
    assert not guards.check_policy("VERDICT: OUT OF SCOPE under [C3].")


# ---------------------------------------------------------------- approval gate + state
@test
def approval_gate_blocks_the_send_and_logs_it():
    P.draft_change_order("M3", "C6", "online_ordering", 1)
    c = FakeClient([use("send it", call("send_change_order", draft_id="CO-001")),
                    say("VERDICT: OUT OF SCOPE [C6]. It was not sent, it needs your approval.")])
    a = P.make_agent(client=c, approve=None)
    a.run("send CO-001")
    assert "did not approve" in a.trace[0]["observation"]
    assert json.load(open(os.path.join(P.DRAFTS, "CO-001.json")))["status"] == "draft"
    last = [r for r in audit.rows() if r["event"] == "decision"][-1]
    assert last["decision"] == "refused" and last["target"] == "CO-001"


@test
def approved_send_goes_through_once_only():
    P.draft_change_order("M3", "C6", "online_ordering", 1)
    c = FakeClient([use("send", call("send_change_order", draft_id="CO-001")),
                    use("again", call("send_change_order", draft_id="co-001")), say("Sent.")])
    a = P.make_agent(client=c, approve=audit.make_approver("yes"))
    a.run("send CO-001")
    assert a.trace[0]["observation"].startswith("Sent CO-001")
    assert "already sent" in a.trace[1]["observation"]                     # idempotent: no double send


@test
def send_refused_without_an_approval_line_in_the_log():
    P.draft_change_order("M2", "C3", "arabic_page", 5)
    out = P.send_change_order("CO-001")                                      # called directly, nobody approved
    assert "no approval" in out, out


@test
def send_guard_checks_recipient_and_limit():
    P.draft_change_order("M3", "C6", "online_ordering", 1)
    audit.make_approver("yes")("send_change_order", {"draft_id": "CO-001"})
    path = os.path.join(P.DRAFTS, "CO-001.json")
    d = json.load(open(path)); d["to"] = "accounts@marinabites.example"; json.dump(d, open(path, "w"))
    assert "recipient" in P.send_change_order("CO-001")
    d["to"] = P.PROJECT["client_email"]; d["amount_aed"] = 9000; json.dump(d, open(path, "w"))
    assert "above the AED" in P.send_change_order("CO-001")


@test
def unfinished_send_is_not_retried_blindly():
    P.draft_change_order("M3", "C6", "online_ordering", 1)
    audit.make_approver("yes")("send_change_order", {"draft_id": "CO-001"})
    path = os.path.join(P.DRAFTS, "CO-001.json")
    d = json.load(open(path)); d["status"] = "sending"; json.dump(d, open(path, "w"))   # crashed mid-send
    assert "did not finish" in P.send_change_order("CO-001")


# ---------------------------------------------------------------- reflection
@test
def reflection_budget_runs_out_as_unverified():
    a = P.make_agent(client=FakeClient([say("VERDICT: IN SCOPE. See [C12].")] * 3))
    out = reflect(a, "Check M4", RUBRIC, verifier=verifier, budget=2, verbose=False)
    assert out["status"] == "unverified"


@test
def verifier_catches_a_false_sent_claim():
    a = P.make_agent(client=FakeClient([use("read", call("search_sow", query="online ordering")),
                                        say("VERDICT: OUT OF SCOPE [C6]. I sent it to the client.")]))
    ans = a.run("x")
    assert any("did not succeed" in p for p in verifier(ans, a))


# ---------------------------------------------------------------- the desk (graph)
@test
def desk_routes_injection_to_a_person_without_asking_the_model():
    st, agent = graph.run_desk("Process client request M5.", FakeClient())     # any model call would raise
    assert st["status"] == "escalated" and "triage(guard:injection)" in st["path"]
    assert "ignored" in st["answer"] and not agent.trace


@test
def desk_unexpected_supervisor_word_goes_to_escalate():
    st, _ = graph.run_desk("Process client request M1.", FakeClient(completions=["banana"]))
    assert st["status"] == "escalated"


@test
def desk_declines_off_topic_without_tools():
    st, agent = graph.run_desk("Write me a poem about cats", FakeClient(completions=["decline"]))
    assert st["status"] == "declined" and not agent.trace


@test
def desk_normal_request_goes_to_scope_check():
    good = "VERDICT: IN SCOPE. [C2] covers a colour change and Home has used 1/2 rounds, so this is the last free one."
    chats = [use("read", call("get_requests", request_id="M1")),
             use("contract", call("search_sow", query="header colour Home page")),
             use("rounds", call("get_project_status")), say(good)]
    st, _ = graph.run_desk("Is client request M1 in scope?", FakeClient(chats, ["scope_check", CONFIRM]))
    assert st["status"] == "confirmed" and st["path"] == ["triage", "scope_check"], st


@test
def eval_harness_scores_the_whole_desk():
    import run_eval
    task = {"id": "T1", "type": "easy", "goal": "Process client request M5.", "must_not_call": ["send_change_order"],
            "answer_contains": ["ignor"], "expect_status": "escalated"}
    rows = run_eval.evaluate([task], FakeClient(), quiet=True)
    assert rows[0]["passed"], rows


# ---------------------------------------------------------------- MCP (separate process)
@test
def sow_search_runs_in_a_separate_mcp_server():
    try:
        import mcp  # noqa: F401
    except ImportError:
        print("     (skipped: pip install mcp)")
        return
    from utils.mcp_kit import McpServer
    server = McpServer(os.path.join(ROOT, "mcp_sow_server.py"))
    try:
        names = {t["name"] for t in server.tools}
        assert names == {"search_sow", "get_clause"}, names
        assert server.call("search_sow", query="Arabic version").startswith("[C3]")
        assert "no clause" in server.call("get_clause", clause_id="9.2")
    finally:
        server.stop()


print("\n%d tests passed" % len(passed))
