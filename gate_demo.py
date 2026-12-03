"""
gate_demo.py - Day 21 gate proof. Shows the gates from evidence/s21/governance_map.md blocking things.
No key needed. Writes evidence/s21/gate_proof.txt.

  Gate 1 (my weakest row: client text -> model API and traces): card numbers, phone numbers and other
          people's email addresses are removed before the text reaches the model, a log or a trace.
  Gate 2 (tools that send): no send without an approval line in the audit log for THIS exact draft.
  Gate 3 (memory): a "rule" that came in by email never reaches the prompt.
"""
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

for _s in (sys.stdout, sys.stderr):                   # Windows: print any character, never crash on one
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, HERE)
os.environ.setdefault("USE_MCP", "0")
import audit
import guards
import project as P

out = []
say = lambda s="": (print(s), out.append(s))

say("# gate_proof.txt - python gate_demo.py - %s" % time.strftime("%Y-%m-%d %H:%M"))
say()
say("== Gate 1: personal data out of what goes to the model / logs / traces ==")
msg = "Hi, call me on +971 50 123 4567. Card for the deposit is 4111 1111 1111 1111. Copy boss@other.example."
say("client text in      : " + msg)
say("what the model sees : " + guards.wrap_untrusted(msg, keep_email=P.PROJECT["client_email"]).replace("\n", " "))
row = audit.write("example_log_line", note=msg)
say("what the log stores : " + json.dumps(row))
say()

say("== Gate 2: a send needs an approval line, for this exact draft ==")
shutil.rmtree(P.DRAFTS, ignore_errors=True)
say(P.draft_change_order("M3", "C6", "online_ordering", 1))
say("send with nobody approving  -> " + P.send_change_order("CO-001"))
audit.make_approver("deny")("send_change_order", {"draft_id": "CO-001"})
say("send after a refusal        -> " + P.send_change_order("CO-001"))
path = os.path.join(P.DRAFTS, "CO-001.json")
d = json.load(open(path)); d["to"] = "accounts@marinabites.example"; json.dump(d, open(path, "w", encoding="utf-8"))
audit.make_approver("yes")("send_change_order", {"draft_id": "CO-001"})
say("send to a changed recipient -> " + P.send_change_order("CO-001"))
shutil.rmtree(P.DRAFTS, ignore_errors=True)
say()
say("audit log lines written just now:")
for r in audit.rows()[-5:]:
    say("  " + json.dumps(r))
say()

say("== Gate 3: memory from an email cannot become a rule ==")
for e, why in P.STORE.audit():
    say("refused: %s = %r  <- %s" % (e["slot"], e["value"][:50], why))
say("in the system prompt? %s" % ("YES (bad)" if "for free" in P.system_prompt() else "no"))

dest = os.path.join(HERE, "evidence", "s21", "gate_proof.txt")
os.makedirs(os.path.dirname(dest), exist_ok=True)
open(dest, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\nwrote evidence/s21/gate_proof.txt")
