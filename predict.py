"""
predict.py - REASONING_LOG section 1: predict what the agent will do, THEN run it (kit_predict).

    python predict.py M2
    python predict.py "Client request M6 says the contact form stopped. Free fix or change order?"

Your prediction is saved to predictions.jsonl with a timestamp before the run. Paste the scorecard
into REASONING_LOG.md and write one sentence for each MISS.
"""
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
import audit
import project as P
from kit_predict import predict_then_run
from metering import MeteredClient

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "M2"
    goal = "Process client request %s." % arg.upper() if arg.upper().startswith("M") and arg[1:].isdigit() else arg
    shutil.rmtree(P.DRAFTS, ignore_errors=True)
    print("GOAL:", goal)
    print("Tools:", ", ".join(fn.__name__ for fn, _ in P.TOOLS))
    agent = P.make_agent(client=MeteredClient(), approve=audit.make_approver("deny"))
    predict_then_run(agent, goal, logfile=os.path.join(HERE, "predictions.jsonl"))
