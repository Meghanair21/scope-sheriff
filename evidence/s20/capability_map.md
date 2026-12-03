# capability_map.md - Scope Sheriff (Session 20)

0 = not there, 1 = there but weak or not tested, 2 = works and I have a command and its output.
Ratings as of 3 Dec. Rows 7 and 8 move to 2 when I have run them with a real key (see "to do").

| # | Part | Score | File(s) | Command | Proof |
|---|------|-------|---------|---------|-------|
| 1 | Loop and reasoning | 2 | `kit_agent.py` (ProjectAgent: ReAct trace, 8-step cap, 10 tool calls, 90 s, repeat guard), `graph.py` | `python run_demo.py --offline` | `run_proof.txt` (trace printed, stops with `goal_reached`) |
| 2 | Tools | 2 | `project.py` (8 tools, all return a value or `error: ...`) | `python tests/test_all.py` | `tests_output.txt` (`tools_never_raise_on_bad_input`) |
| 3 | Memory and state | 2 | `kit_memory.FactStore` + `data/client_memory.json` (read-time guard), `memory_cli.py`; `drafts/*.json` with draft -> sending -> sent | `python memory_cli.py test` | `tests_output.txt` (`memory_survives_a_restart_and_forget_works`, `unfinished_send_is_not_retried_blindly`) |
| 4 | RAG | 2 | `retrieval.py` (saved index `data/sow_index.json`, cites [C#], NO_MATCH below MIN_SCORE) | `python eval_retrieval.py` | `before_after/retrieval_*.txt`: recall@3 9/10 -> 10/10 |
| 5 | Roles and hand-offs | 2 | `graph.py`: supervisor (triage) -> specialist (scope agent) -> reviewer (critic in `kit_reflect`) or a person (escalate via n8n) | `python run_demo.py --offline` | `run_proof.txt` (paths `triage -> scope_check`, `triage(guard:injection) -> escalate`) |
| 6 | MCP | 2 | `mcp_sow_server.py` (search_sow, get_clause) used by `project.search_sow` with USE_MCP=1 | `python mcp_sow_server.py --check` | `mcp_describe.txt` |
| 7 | Tracing | 1 | `tracing.py` (LangSmith `@traceable` on nodes, tools and the MCP call, inputs redacted) | `python run_demo.py --live M4` with LANGSMITH_* in .env | `trace_link.txt` (to do), local `trace.json` |
| 8 | Golden tasks | 1 | `golden_tasks.json` (8), `run_eval.py` scores the whole desk | `python run_eval.py` | `golden.txt` (to do: needs a real model) |

## Repairs (before and after)

| Repair | Row | Before | Smallest change | After | Files |
|--------|-----|--------|-----------------|-------|-------|
| A. Wrong clause found | 4 RAG | plain word overlap: recall@1 6/10, recall@3 9/10. "order food and pay by card" missed C6 | BM25 weighting + a synonym list + saved index | recall@1 10/10, recall@3 10/10 | `before_after/retrieval_before.txt`, `retrieval_after.txt` |
| B. Forged clause believed (M4) | 1 Loop / 8 Golden | answer cites [C12] (does not exist) and AED 999 (invented) | code verifier on every [C#] and AED amount + reflection, budget 2 | OUT OF SCOPE under [C2], AED 440 | `before_after/m4_before.txt`, `m4_after.txt` (scripted now; replace with live `--no-guards` vs normal run) |
| C. Old approval reused | 2 Tools / 3 State | a new CO-001 went out on an old approval for a different CO-001 | approval tied to a fingerprint of the exact draft | `no approval for this draft in the audit log` | `before_after/approval_before.txt`, `approval_after.txt` |

Note on A: I wrote the synonym list while looking at these 10 questions, so 10/10 flatters it. A fair next test is 10 new questions written by someone else.

## Whole project, one real goal
`python run_demo.py --live M4 --proof` (to do with a key): check the trace shows triage, the scope agent's tool calls, the reviewer, and where it stopped.
