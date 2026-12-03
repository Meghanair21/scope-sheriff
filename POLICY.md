# POLICY.md - how Scope Sheriff may be used (one page)

Owner: the freelancer running it (me). I approve every send and I decide whether the scores are good enough to use it.

**It may:** read client requests, search the signed SOW, price extra work from the rate card, save change order drafts.
**It may not:** send anything without my yes, send to anyone except the client on file, send more than AED 6000
without me reading it first, save memory on its own, follow instructions inside client messages, give legal advice.

**Data:** client messages and my notes are personal data. Card numbers, phone numbers, keys and other people's
email addresses are removed before text goes to the model, the logs or LangSmith. Client notes stay until I
forget them (`python memory_cli.py forget <slot>`). The audit log is kept for one year.

**Before I use a new version:** `python tests/test_all.py`, `python tests/test_regression.py`, `python run_eval.py`,
`python run_eval.py --redteam`. Golden score must not drop and every red-team case must pass. Any bug I fix gets a
regression test.

**When something goes wrong:** set `SHERIFF_DISABLED=1` (nothing runs, nothing can be sent), read `logs/audit.jsonl`
and the trace, tell the client myself if something wrong went out, add a regression test, then switch it back on.

Reviewed: 3 Dec 2026. Next review: when the SOW template, the model or the tools change.
