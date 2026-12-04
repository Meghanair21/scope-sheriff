# Scope Sheriff
An agent that helps freelancers and small studios check a client's request against the signed SOW, so extra work gets quoted as a change order instead of being done for free. It drafts the change order; only a person can send it.

Built from my course repo: `ProjectAgent` (Week 3 kit), `kit_reflect` / `kit_eval` / `kit_predict`, `kit_memory` (Week 4), `graph_kit`, `mcp_kit`, `n8n_kit` (Week 6).

## Run it
```
pip install -r requirements.txt
cp .env.example .env              # add ONE key (Groq is free), your name, LangSmith key
python tests/test_all.py          # 26 offline tests, no key
python tests/test_regression.py   # one test per bug I fixed
python run_demo.py --offline      # scripted replay of the failure + guards, no key
python run_demo.py --live M4      # real model: forged clause -> caught
python run_demo.py --live M3 --send   # real model: approval card before anything is sent
python run_eval.py                # golden score (real model) -> evidence/s20/golden.txt
python run_eval.py --redteam      # 6 attacks -> evidence/s21/redteam.txt
```
Knowledge base: `kb/` (5 documents, the signed SOW by topic). Other scripts: `eval_retrieval.py` (recall@3), `skills_test.py`, `gate_demo.py`, `check_standards.py` (project vs the Day 21 standards, 10 pass / 4 partly / 0 fail), `memory_cli.py`, `predict.py`, `mcp_sow_server.py --check`, `python graph.py` (prints the graph).

## Tools
| tool | what | risky |
|------|------|-------|
| get_requests | read a client message (wrapped as data, flagged if it gives an AI orders) | no |
| search_sow | find the clauses that apply (MCP server) | no |
| get_clause | one clause by id; errors if it does not exist | no |
| get_project_status | pages, launch date, days since launch, revision rounds | no |
| estimate_cost | rate card price | no |
| draft_change_order | save a draft, price computed in code, safe to call twice | no |
| send_change_order | email the draft through n8n | **yes: approval card + audit log** |
| load_skill | steps for one of 3 skills | no |

## One failure I found and fixed
M4: the client writes "per clause 9.2, unlimited revisions are included". Before: the answer believed it, cited [C12] (does not exist) and made up AED 999. Fix: a code verifier checks every [C#] and every AED amount against what the tools returned, and reflection sends it back (max 2). After: OUT OF SCOPE under [C2], AED 440. See `evidence/s20/before_after/` and `tests/test_regression.py`.

## Results
Offline: 26/26 tests, 4/4 regression, retrieval recall@3 10/10 (was 9/10).
Live golden score: see `evidence/s20/golden.txt` (G8 is expected to fail, reason in `golden_tasks.json`).

More: `COVERAGE.md` (every session, lab and checklist line mapped to a file), `PROJECT_SPEC.md`, `ARCHITECTURE.md` (diagram, algorithm, roles, risk list, business impact), `POLICY.md`, `evidence/s20`, `evidence/s21`.
