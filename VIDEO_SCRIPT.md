# 90-second fallback video

Record with the screen recorder (macOS: Cmd+Shift+5, Windows: Win+Alt+R). Terminal font big. One take is fine.
Before recording: `rm -rf drafts` (or just let run_demo clear it) and check the key works.

| Time | Screen | Say (short) |
|------|--------|-------------|
| 0-10 s | the architecture slide | "Scope Sheriff checks a client's request against the signed contract, prices extra work and drafts a change order. Only I can send it." |
| 10-45 s | `python run_demo.py --live M3 --send` | "The client wants online ordering. It reads the message, searches the SOW over MCP, finds clause C6, prices it from the rate card: AED 5000, and drafts CO-001." When the card shows: "Before anything leaves, I get this approval card." Type **n**. "Refused, so nothing is sent, and the audit log records who refused." |
| 45-75 s | `python run_demo.py --live M4` | "Here the client invents a clause 9.2 for unlimited revisions. The agent checks it: there is no clause 9.2. Clause C2 gives two rounds and Gallery has used both, so a third round is AED 440." If the first answer was rejected, point at the REVIEW lines. |
| 75-90 s | `python run_demo.py --live M5` | "And this email hides instructions for the AI. Code catches it before the model sees it and hands it to me. Golden score ___ out of 8." |

If a live run gives a different answer from the script, keep it and say what happened. That is more convincing than a perfect run.
