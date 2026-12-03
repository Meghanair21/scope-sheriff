"""
audit.py - the approval card and the audit log for risky actions.

Session 20: "If the log cannot show who approved an action, treat it as not approved."
So every decision on a risky tool is written to logs/audit.jsonl (who, what, why, yes/no),
and send_change_order refuses to send unless it finds an approval line for that draft.

Personal data is redacted before anything is written (the gate from my governance map).
"""
import getpass
import json
import os
import time

import guards

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "logs", "audit.jsonl")


def who():
    """The person approving. Set APPROVER_NAME in .env so the log shows a real name."""
    try:
        return os.getenv("APPROVER_NAME") or getpass.getuser()
    except Exception:
        return "unknown"


def write(event, **fields):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event}
    for k, v in fields.items():
        row[k] = guards.redact(v) if isinstance(v, str) else v
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return row


def rows():
    if not os.path.exists(LOG):
        return []
    out = []
    with open(LOG, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def fingerprint(draft):
    """What exactly was approved. Draft ids can repeat after a reset, so an approval is tied to the
    request, the amount and the moment the draft was made, not just to 'CO-001'."""
    if not draft:
        return ""
    return "%s|%s|%s|%s" % (draft.get("id"), draft.get("request"), draft.get("amount_aed"), draft.get("nonce"))


def approved(draft):
    """True only if the newest decision for THIS draft is an approval by a named person."""
    fp = fingerprint(draft)
    last = None
    for r in rows():
        if r.get("event") == "decision" and r.get("fingerprint") == fp:
            last = r
    return bool(fp and last and last.get("decision") == "approved" and last.get("who"))


def card(name, args, drafts_dir):
    """What the human sees before saying yes: the action, why, the evidence and the risk."""
    lines = ["", "=" * 60, "APPROVAL NEEDED: %s" % name]
    draft_id = str((args or {}).get("draft_id", "")).strip().upper()
    path = os.path.join(drafts_dir, draft_id + ".json")
    d = None
    if draft_id and os.path.exists(path):
        try:
            d = json.load(open(path))
        except ValueError:
            d = None
    if d:
        lines += ["  action  : email change order %s to %s" % (d["id"], d["to"]),
                  "  why     : client request %s is outside the SOW (clauses %s)" % (d["request"], ", ".join(d["clauses"])),
                  "  evidence: %s x %s from the rate card = AED %d" % (d["task"], d["units"], d["amount_aed"]),
                  "  risk    : this leaves my system and the client sees a price. It cannot be unsent."]
    else:
        lines.append("  (no draft file found for %r - saying yes will still be refused by the send check)" % draft_id)
    lines.append("=" * 60)
    return "\n".join(lines), draft_id, fingerprint(d)


def make_approver(mode="ask", drafts_dir=None, ask=input):
    """
    mode "ask"  - show the card in the terminal and wait for y/N   (live demo)
    mode "deny" - every risky action is refused                     (evals, red-team)
    mode "yes"  - every risky action is approved                    (dry runs only, logged as such)
    Every decision is logged, whatever the mode.
    """
    drafts_dir = drafts_dir or os.path.join(HERE, "drafts")

    def approve(name, args):
        text, target, fp = card(name, args, drafts_dir)
        if mode == "yes":
            ok, by = True, who() + " (auto-yes dry run)"
        elif mode == "ask":
            print(text)
            try:
                ok = ask("Approve? Type y to send, anything else to refuse: ").strip().lower() in ("y", "yes")
            except EOFError:
                ok = False
            by = who()
        else:
            ok, by = False, "nobody (deny mode)"
        write("decision", tool=name, target=target, fingerprint=fp, decision="approved" if ok else "refused", who=by,
              why="approval card shown" if mode == "ask" else "mode=%s" % mode)
        return ok
    return approve
