# REASONING_LOG.md - my thinking, in my words

(Template from Week 3. Fill every section yourself. The notes in brackets are facts you can check, not answers to copy.)

## 1. Predictions on my agent
Run `python predict.py M2`, `python predict.py M6`, `python predict.py M4` (or your own goals). Write the prediction BEFORE it runs.

| # | Goal I tried | What I predicted (steps / tools / stop) | What happened | If I missed: why was I wrong? (1 sentence) |
|---|--------------|------------------------------------------|---------------|---------------------------------------------|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

[Hint: load_skill counts as a step. Several tool calls in one model turn count as ONE step.]

## 2. One bug, explained from the trace
- Symptom:
- Where I saw it:
- The line responsible and why:
- My fix, and the evidence it worked (before/after):

[Candidates with real evidence: (a) the old-approval bug: `send_refused_without_an_approval_line_in_the_log` failed with "Sent CO-001 ..." because `audit.approved()` matched only the id "CO-001" and ids restart after drafts/ is cleared. Fix: fingerprint. Files: evidence/s20/before_after/approval_*.txt, regression bug4. (b) the M4 forged clause, from your own live `--no-guards` vs normal run.]

## 3. Three things I can explain without notes
1.
2.
3.

[Ideas: why the injection route is decided by code and not by the supervisor; why the verifier runs before the critic; why draft_change_order must be safe to call twice when reflection re-runs the agent.]

## 4. AI-use log
| What I asked | What the AI said / produced (1 line) | What I checked myself (how) | What I changed or rejected |
|--------------|--------------------------------------|------------------------------|-----------------------------|
| Pick a project idea and build the first version (scope-sheriff draft) | | | |
| Rebuild against the handout + Day 21 sheet (3 Dec) | Rewrote tools, guards, desk, evals, evidence; found and fixed the old-approval bug; fixed mcp_kit for mcp 2.x | | |
| | | | |

## 5. Exit ticket
- The check that would have caught my last bug is:
- One thing my AI assistant told me that I verified myself:
- One thing I would NOT trust my agent to do without approval:
