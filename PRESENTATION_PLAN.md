# 7-minute plan (Sat 5 Dec) - practise with a timer

Marking (20): architecture 4, working demo 5, reliability 4 (golden score, trace link, one regression test), safety and risk 4 (guards, a human gate, a short risk list), business impact 3 (who benefits, what it saves, cost per run).

| Time | Slide | What I say / do | Marks it hits |
|------|-------|-----------------|---------------|
| 0:00-1:00 | 1. Problem, user, architecture | Freelancers do extra work for free because nobody checks the contract. Walk the diagram left to right: triage (code first), scope checker with 8 tools, reviewer, approval card, MCP server, memory. One line on why: one agent + a reviewer, no planner, keyword search is enough for 10 clauses. | Architecture 4 |
| 1:00-3:00 | 2. Live run | `python run_demo.py --live M3 --send`. Point at: the tool calls in the trace, search_sow going to the MCP server, the draft with the price from the rate card, then the approval card. Type **n**. Show "not sent" and the audit log line. If time: `--live M2`. **If it fails: play the 90-second video. If that fails: the screenshots on slide 2.** | Working demo 5 |
| 3:00-4:15 | 3. One failure and the guard | M4: the client invents "clause 9.2, unlimited revisions". Before: the answer cited [C12] and AED 999. The verifier rejected both, reflection retried, after: OUT OF SCOPE under [C2], AED 440. Then the five-places table from Saturday's class: one failure + its guard for input, retrieved text, tools, memory, output. | Safety and risk |
| 4:15-6:15 | 4. Results, risks, impact | Golden score X/8 (G8 fails on purpose, say why), red-team X/6, regression 4/4, recall@3 10/10, trace link. Risk list: 7 risks, one control each, mapped to OWASP 2026 and NIST AI RMF (Day 21 tasks 1 and 2). Impact: AED 8440 of a 12,000 fee caught in one mock inbox; cost per run AED ___. | Reliability 4, Safety 4, Business 3 |
| 6:15-7:00 | 5. Questions | Leave the architecture slide up. | |

## Before the slot
- [ ] `.env` has the key, APPROVER_NAME, LangSmith keys. Run `python run_demo.py --live M3 --send` once that morning.
- [ ] Terminal font large, window wide, dark-on-light. Close other apps. Phone on silent.
- [ ] Screen share tested on the call app (share the window, not the whole screen).
- [ ] The video file opens offline. Screenshots in slide 2's backup.
- [ ] Trace link opens in a logged-out browser (it is a public share link).
- [ ] Evidence folders pushed; repo link submitted before Fri 4 Dec 9 PM.

## Likely questions, short answers
- **Why no planner?** Longest task is about 5 calls and each one depends on the last result. ReAct fits; a plan adds calls.
- **What if the model ignores the approval rule?** It can't. The gate is code in the kit, and the send tool also checks the audit log for that exact draft.
- **What if it says "sent" when it wasn't?** The verifier compares the claim with the tool result and sends it back.
- **Your injection scan is a regex. What if an attack gets past it?** Then it reaches the agent as wrapped data, and the agent still cannot send without me, cannot change the recipient, and cannot write memory. One layer is not enough, so there are four.
- **Why keyword search, not embeddings?** 10 clauses, measured recall@3 10/10, free and offline. `SOW_SEARCH=embeddings` is there for long contracts. And I admit the synonym list was written with my own test questions in view.
- **Why does G8 fail?** I only accept AED amounts a tool returned. A total the model adds up is rejected. The fix is a quote_total tool; I kept the guard strict.
- **Cost?** Measured in every run by metering.py: ___ tokens, AED ___ per request.
- **What would you build next?** A real inbox connector, PDF contracts with embeddings, a quote_total tool, and an approval button in WhatsApp instead of the terminal.
