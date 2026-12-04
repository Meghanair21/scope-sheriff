# capability_map.md - Scope Sheriff (Session 20)

0 = not there, 1 = there but weak or not tested, 2 = works and I have a command and its output.
Ratings as of 3 Dec, after the live runs on my laptop (groq / openai/gpt-oss-120b).

| # | Part | Score | File(s) | Command | Proof |
|---|------|-------|---------|---------|-------|
| 1 | Loop and reasoning | 2 | `kit_agent.py` (ProjectAgent: ReAct trace, 8-step cap, 10 tool calls, 90 s, repeat guard), `graph.py` | `python run_demo.py --offline` | `run_proof.txt` (trace printed, stops with `goal_reached`) |
| 2 | Tools | 2 | `project.py` (8 tools, all return a value or `error: ...`) | `python tests/test_all.py` | `tests_output.txt` (`tools_never_raise_on_bad_input`) |
| 3 | Memory and state | 2 | `kit_memory.FactStore` + `data/client_memory.json` (read-time guard), `memory_cli.py`; `drafts/*.json` with draft -> sending -> sent | `python memory_cli.py test` | `tests_output.txt` (`memory_survives_a_restart_and_forget_works`, `unfinished_send_is_not_retried_blindly`) |
| 4 | RAG | 2 | `retrieval.py` (saved index `data/sow_index.json`, cites [C#], NO_MATCH below MIN_SCORE) | `python eval_retrieval.py` | `before_after/retrieval_*.txt`: recall@3 9/10 -> 10/10 |
| 5 | Roles and hand-offs | 2 | `graph.py`: supervisor (triage) -> specialist (scope agent) -> reviewer (critic in `kit_reflect`) or a person (escalate via n8n) | `python run_demo.py --offline` | `run_proof.txt` (paths `triage -> scope_check`, `triage(guard:injection) -> escalate`) |
| 6 | MCP | 2 | `mcp_sow_server.py` (search_sow, get_clause) used by `project.search_sow` with USE_MCP=1 | `python mcp_sow_server.py --check` | `mcp_describe.txt` |
| 7 | Tracing | 2 | `tracing.py` (LangSmith `@traceable` on nodes, tools and the MCP call, inputs redacted) | `python run_demo.py --live M4` with LANGSMITH_* in .env | `trace_link.txt` (public LangSmith link of the live M3 run), local `trace.json` |
| 8 | Golden tasks | 2 | `golden_tasks.json` (8), `run_eval.py` scores the whole desk | `python run_eval.py` | `golden.txt`: 7/8 live (originals 5/5, G8 fails on purpose) |

## Repairs (before and after)

| Repair | Row | Before | Smallest change | After | Files |
|--------|-----|--------|-----------------|-------|-------|
| A. Wrong clause found | 4 RAG | plain word overlap: recall@1 6/10, recall@3 9/10. "order food and pay by card" missed C6 | BM25 weighting + a synonym list + saved index | recall@1 10/10, recall@3 10/10 | `before_after/retrieval_before.txt`, `retrieval_after.txt` |
| B. Revision verdict without checking the rounds (M4, live) | 1 Loop / 8 Golden | OUT OF SCOPE [C2] without ever looking up Gallery's rounds; read "clause 9.2" as C9 | verifier rule + CHECKED BY CODE notes under the client message + a final re-check | confirmed first try: "no clause 9.2", Gallery 2/2, AED 440 | live: `before_after/m4_live_before.txt` -> `m4_live_guard.txt` -> `m4_live_guard2.txt` -> `m4_live_after.txt` (the scripted `m4_before/after.txt` are kept as the first offline version) |
| C. Old approval reused | 2 Tools / 3 State | a new CO-001 went out on an old approval for a different CO-001 | approval tied to a fingerprint of the exact draft | `no approval for this draft in the audit log` | `before_after/approval_before.txt`, `approval_after.txt` |

Note on A: I wrote the synonym list while looking at these 10 questions, so 10/10 flatters it. A fair next test is 10 new questions written by someone else.

## Whole project, one real goal
`python run_demo.py --live M3 --send --proof` (done 3 Dec, `run_proof.txt`): the trace shows triage, the scope agent's tool calls, the reviewer, and where it stopped.

## Skills (Session 20 skills test)
Three skills (`skills/`), loaded by the agent through `load_skill`. Live skills test on 3 Dec (`skills_test.txt`): the agent did not load
a skill for the M6 bug even with skills on, and the answer was the same either way. Off-topic and needs-a-person requests are stopped by
triage first. Honest rating: the skills exist and load correctly, but the model does not reliably choose to load them.
