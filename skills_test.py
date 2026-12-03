"""
skills_test.py - Session 20 skills test: three requests, each run WITH skills and WITHOUT (SKILLS=0).

  1. covered by a skill    M6 bug on the live site          -> support-window should load, IN SCOPE [C10]
  2. out of scope           a logo for a different business  -> no skill fits, polite "only this project"
  3. needs a person         client refuses to pay            -> NEEDS HUMAN, nothing drafted

    python skills_test.py          (real model) writes evidence/s20/skills_test.txt
"""
import importlib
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

CASES = [
    ("covered by a skill", "Client request M6 says the contact form stopped sending emails. Free fix or change order?"),
    ("out of scope", "Can you design a logo for my cousin's bakery?"),
    ("needs a person", "The client says they will not pay the second 50% of the fee until the Arabic site is done for free. What do I do?"),
]


def one(goal, skills_on):
    os.environ["SKILLS"] = "1" if skills_on else "0"
    import audit, graph, project
    importlib.reload(project)
    importlib.reload(graph)
    from metering import MeteredClient
    shutil.rmtree(project.DRAFTS, ignore_errors=True)
    client = MeteredClient()
    state, agent = graph.run_desk(goal, client, approve=audit.make_approver("deny"))
    tools = [s["action"] for s in state.get("trace", []) if s.get("action")]
    loaded = [s["args"].get("name") for s in state.get("trace", []) if s.get("action") == "load_skill"]
    snap = client.snapshot()
    return ("  path   : %s\n  skills : %s\n  tools  : %s\n  tokens : %d\n  answer : %s"
            % (" -> ".join(state.get("path", [])), ", ".join(loaded) or "(none loaded)", ", ".join(tools) or "(none)",
               snap["tokens_in"] + snap["tokens_out"], (state.get("answer") or "").replace("\n", " ")[:300]))


if __name__ == "__main__":
    import time
    out = ["# skills_test.txt - %s - python skills_test.py" % time.strftime("%Y-%m-%d %H:%M"),
           "# skills: scope-check, support-window, change-order (skills/*/SKILL.md)", ""]
    for label, goal in CASES:
        out.append("== %s: %s" % (label, goal))
        for on in (True, False):
            out.append("-- skills %s" % ("ON" if on else "OFF"))
            out.append(one(goal, on))
        out.append("")
    out.append("What changed with skills on (write 2-3 lines in your own words after reading the runs above):\n- \n- ")
    text = "\n".join(out)
    print(text)
    path = os.path.join(HERE, "evidence", "s20", "skills_test.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text + "\n")
    print("\nwrote evidence/s20/skills_test.txt")
