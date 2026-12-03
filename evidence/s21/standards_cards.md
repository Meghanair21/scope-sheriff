# Standards Card - Day 21
Agentic AI Engineering | Individual task
Name: ____________   Date: 3 December 2026
Project: Scope Sheriff (checks client requests against a signed SOW, prices extra work, drafts change orders, sends only with a human yes)

## Card 1

| | |
|---|---|
| Standard or framework | ISO/IEC 42001:2023 - Information technology, Artificial intelligence, Management system |
| Published by, and year | ISO and IEC (joint committee), edition 1, December 2023 |
| What it is for (one line) | Requirements for an organisation to set up, run and keep improving a management system for the AI it builds or uses |
| Is it a certification, a framework, or a law? | Certification. It is a management system standard, so an organisation can be audited and certified against it |
| Requirement or function 1 that touches an agent system | Leadership and policy: a written AI policy and clear roles, so someone is accountable for what the AI does |
| Requirement or function 2 | Planning: assess AI risks and the impact of the AI system on the people it affects, then choose controls |
| Requirement or function 3 | Performance evaluation and improvement: monitor and measure, keep records, review, fix problems and stop them coming back |
| One control I could show in MY project (name the file or feature) | `logs/audit.jsonl`: every risky decision records who, what and why; plus the risk list in `ARCHITECTURE.md` (one control per risk) |
| Would my project pass this today? yes / partly / no, and why (one line) | Partly: I have a risk list, controls, records and a regression set, but no written impact assessment and no review cycle; it is one person's project, not an organisation |
| Source URL and date accessed | https://www.iso.org/standard/42001 (ISO catalogue page; the standard itself is paid, CHF 225, so I used the official summary), accessed 3 Dec 2026 |

## Card 2

| | |
|---|---|
| Standard or framework | NIST AI Risk Management Framework 1.0 (NIST AI 100-1) |
| Published by, and year | NIST (US National Institute of Standards and Technology), January 2023. Generative AI Profile (NIST AI 600-1) added July 2024. NIST says a revision is in progress |
| What it is for (one line) | Helps organisations find and manage the risks AI systems create for people, organisations and society |
| Is it a certification, a framework, or a law? | Framework, for voluntary use. No certification, not a law |
| Requirement or function 1 that touches an agent system | GOVERN: culture, policies and accountability across the whole lifecycle (cuts across the other three) |
| Requirement or function 2 | MEASURE: test and evaluate the system with methods you can repeat, and track the results |
| Requirement or function 3 | MANAGE: rank the risks, act on them, and have a plan for when things go wrong (MAP, the fourth function, sets the context first: who uses it and who could be harmed) |
| One control I could show in MY project (name the file or feature) | MEASURE: `run_eval.py` runs 8 golden tasks and 6 red-team attacks; `tests/test_regression.py` keeps fixed bugs fixed |
| Would my project pass this today? yes / partly / no, and why (one line) | Partly: MAP, MEASURE and MANAGE are covered by files and tests; GOVERN is thin (a one-page POLICY.md, one owner, no incident drill) and the live scores are not in yet |
| Source URL and date accessed | https://www.nist.gov/itl/ai-risk-management-framework and https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf, accessed 3 Dec 2026 |

My Day 20 guards, one NIST function each:

| Guard (guards.md) | Function |
|-------------------|----------|
| POLICY.md, named approver in the audit log, kill switch | GOVERN |
| PROJECT_SPEC user + situation, risk list by the five places | MAP |
| golden tasks, red-team set, regression tests, recall@3, cost per task | MEASURE |
| injection routing, approval card, send check, budgets, UNVERIFIED label, escalation to me | MANAGE |

## Card 3

| | |
|---|---|
| Standard or framework | OWASP Top 10 for LLM Applications, 2026 edition |
| Published by, and year | OWASP GenAI Security Project, 2026 (released August 2026, replaces the 2025 list) |
| What it is for (one line) | The ten most serious security risks in apps built on language models, each with ways to reduce it |
| Is it a certification, a framework, or a law? | Framework (a community guidance list). Voluntary, no certification |
| Requirement or function 1 that touches an agent system | LLM01 Prompt Injection: text the model reads (an email, a document) tries to give it orders |
| Requirement or function 2 | LLM03 Excessive Agency: the agent has more tools, permissions or freedom than the job needs (moved up from 6th in 2025) |
| Requirement or function 3 | LLM07 Misinformation: confident, wrong output, like an invented clause or price |
| One control I could show in MY project (name the file or feature) | LLM03: only one risky tool, behind an approval card; the recipient is fixed in code and there is an AED 6000 cap (`guards.check_send`, `audit.py`) |
| Would my project pass this today? yes / partly / no, and why (one line) | Mostly yes for LLM01, LLM03, LLM06 (budgets) and LLM07 (code verifier); partly for LLM04 Supply Chain, because I do not pin package versions or check the MCP server's descriptions automatically |
| Source URL and date accessed | Official project repo: https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/README.md (project site: https://genai.owasp.org/llm-top-10/), accessed 3 Dec 2026 |

## Finish with one question
Which TWO of the requirements above would my project fail today, and what is the smallest fix for each?

1. **ISO 42001 leadership and policy / NIST GOVERN: nothing written down said who is accountable or what to do when it goes wrong.**
   Smallest fix: a one-page `POLICY.md` (what it may and may not do, who approves, the kill switch, what to do after a bad send, a review date). Done on 3 Dec.
2. **NIST MEASURE: no measured live score yet.** All my evidence so far is offline tests and a scripted model.
   Smallest fix: run `python run_eval.py` and `python run_eval.py --redteam` with a real key and commit `golden.txt`, `redteam.txt` and the reports, including the failures.
