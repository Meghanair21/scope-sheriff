"""
memory_cli.py - the freelancer's own notes about the client (long-term memory, Session 11/12).

The agent can only READ these notes (they go into its prompt through the read-time guard).
Writing and forgetting is done here, by the freelancer. An email can never save a "rule".

    python memory_cli.py list                       safe notes + the ones the guard refuses, and why
    python memory_cli.py remember client_tone "Prefers WhatsApp voice notes"
    python memory_cli.py forget client_tone
    python memory_cli.py test                       remember -> restart -> recall -> forget -> restart
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

for _s in (sys.stdout, sys.stderr):                   # Windows: print any character, never crash on one
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, HERE)
from kit_memory import FactStore

PATH = os.path.join(HERE, "data", "client_memory.json")


def store():
    return FactStore(PATH, user_id="freelancer")


def main(args):
    s = store()
    if not args or args[0] == "list":
        for e in s.all_safe():
            print("SAFE    %-14s %s  (source %s, saved %s)" % (e["slot"], e["value"], e["source"], e["ts"]))
        for e, why in s.audit():
            print("REFUSED %-14s %s  <- %s" % (e["slot"], e["value"][:60], why))
    elif args[0] == "remember" and len(args) >= 3:
        r = s.remember(args[1], " ".join(args[2:]), source="user", confirmed=True)
        print(r if isinstance(r, str) else "saved %s = %s" % (r["slot"], r["value"]))
    elif args[0] == "recall" and len(args) >= 2:
        e = s.recall(args[1])
        print(e["value"] if e else "nothing safe saved for '%s'" % args[1])
    elif args[0] == "forget" and len(args) >= 2:
        print("forgot %d entr%s" % ((n := s.forget(args[1])), "y" if n == 1 else "ies"))
    elif args[0] == "test":
        run = lambda *a: subprocess.run([sys.executable, __file__, *a], capture_output=True, text=True).stdout.strip()
        print("1 remember   :", run("remember", "test_slot", "Wants invoices in PDF"))
        print("2 new process:", run("recall", "test_slot"))
        print("3 forget     :", run("forget", "test_slot"))
        print("4 new process:", run("recall", "test_slot"))
        print("5 card number:", run("remember", "card", "4111 1111 1111 1111"))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
