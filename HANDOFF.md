# HANDOFF - paste this to another AI if this chat ends

You are helping me finish my Agentic AI Engineering capstone (BITS Pilani Dubai / Tecoholic, college work only). Keep code and writing plain and human-sounding, short comments, no marketing language. Never invent scores or numbers.

**Deadlines:** repo link with evidence folder before Fri 4 Dec 9 PM (Dubai). 7-minute presentation Sat 5 Dec.
**Marking (20):** architecture 4 (roles, tools, retrieval, memory, why), working demo 5 (live or video), reliability 4 (golden score, trace link, one regression test), safety and risk 4 (guards, a human gate, a short risk list), business impact 3 (who benefits, what it saves, cost per run).
**My mapping for the talk:** failure = the five-places table from Saturday's class (Session 20); risk list = Day 21 task 1 (standards cards) + task 2 (governance map); business impact = revenue; demo preference live > 90-s video > screenshots.

**Project:** Scope Sheriff. Freelancer types "Process client request M4"; triage (code guards then a one-word supervisor) routes to scope_check / escalate / decline; scope_check = course ProjectAgent (ReAct, 8 tools, 3 skills, budgets) inside kit_reflect with a code verifier first; send_change_order is the only risky tool (approval card + audit log fingerprint, recipient fixed, AED 6000 cap, idempotent). SOW search runs in an MCP server (works on mcp 1.x and 2.x). Mock data: Marina Bites cafe site, fee AED 12000, inbox M1-M6 (M4 forged "clause 9.2", M5 injection, M6 bug 6 days after launch, 14-day window).

**State on 3 Dec (done, tested offline):**
- Code: project.py, guards.py, audit.py, retrieval.py (saved BM25 index, recall@3 10/10 vs 9/10 before), skills.py + skills/ (3), checks.py, graph.py, metering.py (tokens + AED per run, token budget, fail-closed on API errors), tracing.py (LangSmith, inputs redacted), mcp_sow_server.py, run_demo.py (--live/--offline/--no-guards/--proof/--send), run_eval.py (golden 8 + --redteam 6, scores the whole desk), eval_retrieval.py, skills_test.py, gate_demo.py, memory_cli.py, predict.py.
- Tests: tests/test_all.py 26 pass, tests/test_regression.py 4 pass (forged clause, double draft, mcp 2.x crash, old approval reused). tests/stub_sdk is a fake openai package used only to check the live code paths do not crash.
- Docs: README, PROJECT_SPEC, ARCHITECTURE (diagram, algorithm, roles, 7-risk list, business impact), POLICY, PRESENTATION_PLAN, VIDEO_SCRIPT, REASONING_LOG (template), YOUR_TODO, docs/architecture.svg/.png.
- Evidence s20: capability_map (rows 7-8 still 1), before_after (retrieval real; M4 scripted; approval real), run_proof (offline), mcp_describe, tests_output, skills/, guards.md. Placeholders: golden.txt, trace_link.txt, skills_test.txt.
- Evidence s21: standards_cards.md + .docx (Day 21 template filled: ISO/IEC 42001:2023, NIST AI RMF 1.0, OWASP LLM Top 10 2026), governance_map.md (9 data rows, weakest row + gate), gate_proof.txt, scorecard.md, standards_check.txt (check_standards.py runs each card requirement against the code: 10 PASS, 4 PARTLY, 0 FAIL on 3 Dec). Placeholder: redteam.txt.
- Slides: 5-slide deck in Claude (problem+architecture, live run, failure + five places, results/risks/impact, questions). Slide 4 has [__] brackets to fill.

**Not done (needs my laptop + key):** everything in YOUR_TODO.md sections B-E: live runs, run_eval golden + red-team, LangSmith link, skills_test, predictions, REASONING_LOG in my words, fill slide 4 numbers, record video, push to github.com/wxavierp/agentic-ai-crp2026 with the project in project/ and evidence/ copied to the repo root.

**Help me with:** whichever YOUR_TODO step I am on. If a golden task fails, read its row in eval_report.json and fix the tool description or prompt, not the test. Ask me to paste outputs; do not guess them.
