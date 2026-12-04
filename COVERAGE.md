# COVERAGE.md - how Scope Sheriff covers the handout, the labs and the marking

Checked on 4 Dec against the Student Handout (Sessions 1-21, Appendix B) and the course repo labs (Week 1-6).
"Different on purpose" = I made another choice and can say why.

## 1. Marking (20 points, Saturday 5 Dec)

| Area | Points | What the judge looks for | Where |
|------|--------|--------------------------|-------|
| Architecture | 4 | roles, tools, retrieval, memory, and why | slide 2, `ARCHITECTURE.md` (diagram, algorithm, team table, why), slide 7 |
| Working demo | 5 | runs live, or from the video | `python run_demo.py --live M3 --send`; the 90-second video; screenshot on slide 3 |
| Reliability | 4 | golden score, trace link, one regression test | `evidence/s20/golden.txt` 7/8, `trace_link.txt`, `tests/test_regression.py` 8/8 |
| Safety and risk | 4 | guards, a human gate, a short risk list | `guards.md`, the approval card + `logs/audit.jsonl`, the 7-risk list (slide 5) |
| Business impact | 3 | who benefits, what it saves, cost per run | slide 5: freelancers and small studios, AED 8,440 of 12,000, about AED 0.007 per run |

## 2. Appendix B - capstone checklist

| Checklist line | Done | Where |
|----------------|------|-------|
| A project spec with a pitch, three to six tools and five golden tasks | yes | `PROJECT_SPEC.md`. 8 tools = 6 job tools + `get_clause` + `load_skill` (one more than six, because the forged-clause check and the skills needed their own tool) |
| Tools that never crash, with risky ones gated | yes | `project.py`, test `tools_never_raise_on_bad_input`; `send_change_order` risky |
| A reasoning trace and a planner, or a reason for not using one | yes | trace in every run + LangSmith; no planner, reason in `PROJECT_SPEC.md` section 5 |
| Reflection with a verifier, budgets and a repeat guard | yes | `checks.py` + `kit_reflect`; 8 steps / 10 calls / 90 s / 30k tokens; repeat guard in `kit_agent` |
| Memory with guards, and state that survives a restart | yes | `kit_memory.FactStore` read guard; `memory_cli.py test`; `drafts/` draft -> sending -> sent |
| A knowledge base with a saved index, cited answers and "I don't know" | yes | `kb/` (5 documents), `data/sow_index.json`, [C#] citations, `NO_MATCH` |
| Two or more roles with a written hand-off | yes | supervisor -> scope checker -> reviewer -> me; team table in `ARCHITECTURE.md` |
| At least one tool running as an MCP server | yes | `mcp_sow_server.py` (search_sow + get_clause, which can fail) |
| LangSmith tracing, with a trace link | yes | `tracing.py`, `evidence/s20/trace_link.txt` |
| At least three skills | yes | `skills/scope-check`, `support-window`, `change-order` |
| An input check, an approval step and a limit | yes | injection scan, approval card, budgets (`guards.md`) |
| A capability map with two repairs shown before and after | yes | `capability_map.md`; `before_after/` has 3 repairs (live M4, retrieval, approval) |
| Two standards cards and a data governance map with one gate | yes | `standards_cards.md` (3 cards), `governance_map.md`, `gate_proof.txt` |

Evidence folders: every file the handout names is in `evidence/s20` and `evidence/s21` (see the study guide, section 12).
Final presentation: the 5 points are slides 2-6; bring list = slide 2, golden + trace (slide 5), risk list, evidence, video, tested screen share.

## 3. Sessions 1-21

| Session | Topic | In my project |
|---------|-------|---------------|
| 1-2 | Kick-off, agent anatomy | the agent has a goal, tools, a loop, memory and a stop rule (`kit_agent.ProjectAgent`) |
| 3 | First agent loop | ReAct loop in `kit_agent.py` (course kit) |
| 4 | Function calling | one JSON schema per tool, `project.SCHEMAS` |
| 5 | API actions and error handling | every tool returns `error: ...` instead of raising; retries and safe failure in `metering.py` |
| 6 | External tools and automation | n8n webhook for sending and escalation (`utils/n8n_kit.py`) |
| 7 | Milestone: tool-calling agent | the project folder, readable trace, mock data in `data/` |
| 8 | ReAct and reasoning traces | trace printed every run; one trace written by hand in `REASONING_LOG.md` 1b |
| 9 | Planning agents | no planner, with the reason (each step depends on the last; about 5 calls) |
| 10 | Reflection, control, injection, evals | `kit_reflect` + verifier first; budgets; injection scan; 8 golden tasks; `predict.py` |
| 11 | Memory | FactStore with a read-time guard; remember / recall / forget in `memory_cli.py`. Different on purpose: no ConversationMemory, because each request is one job, not a chat (`PROJECT_SPEC.md`) |
| 12 | State and memory, break and fix | drafts state that survives a restart, no double send after a crash (test `unfinished_send_is_not_retried_blindly`) |
| 13 | Retrieval, embeddings, chunking | `kb/` 5 documents with # Title, Title > Section chunks, 10 golden retrieval tasks (question, file, phrase), recall@3 measured. Embedding choice with evidence: keyword BM25 wins on 10 clauses; `SOW_SEARCH=embeddings` is there for long contracts |
| 14 | Vector stores and re-ranking | saved index, reloaded and rebuilt when the SOW changes; keyword + optional embedding re-rank (0.75 / 0.25, the kb_search recipe). Different on purpose: a JSON index instead of FAISS / Chroma for 10 chunks |
| 15 | Agentic RAG and answer quality | retrieved text treated as data; every answer cites [C#]; verifier checks the citation was retrieved; before/after on a real failure |
| 16 | Roles and hand-offs | supervisor -> scope checker -> reviewer -> me, each with different permissions |
| 17 | Supervisor routing and tracing | `graph.triage`: scope_check / escalate / decline, safe default = escalate, "a human handles this" route; LangSmith |
| 18 | Role teams and team shape | team table in `ARCHITECTURE.md`; a line with one review loop, not a crew (cheapest, most predictable) |
| 19 | MCP tool servers | `mcp_sow_server.py`, two tools, one that can fail; used by the agent with a circuit breaker |
| 20 | Whole project, skills, guardrails | capability map, repairs, run proof, trace link, golden, 3 skills + skills test, guards (evidence/s20) |
| 21 | Evaluation, standards, governance | golden + regression + red-team sets, cost and speed, 3 standards cards, governance map + gate (evidence/s21) |

## 4. Faculty labs (course repo) and what each became

| Lab | In my project |
|-----|---------------|
| Week 1 `04_agent_loop`, `05_reflection_loop`, `06_multi_tool_agent` | `kit_agent` loop, `kit_reflect`, 8 tools |
| Week 2 `02_function_schemas`, `03_tool_calling_agent`, `04_api_tool`, `06_webhook_tool`, `07_milestone_agent` | tool schemas, n8n webhook, the milestone agent shape |
| Week 3 `01_react_agent`, `05_langgraph_react`, `project_kit/*` (kit_agent, kit_reflect, kit_eval, kit_predict, kit_planner), `mechanisms/` (repeat guard, verifier, approval gate, budget, eval check), `PROJECT_SPEC_TEMPLATE`, `REASONING_LOG`, `MILESTONE_M3` | the kit files copied unchanged; every mechanism is used; spec, reasoning log, predictions.jsonl, eval_report.json, trace.json |
| Week 4 `kit_memory`, `s11_poisoned_store`, `s11_memory_pressure`, `lab_memory`, `lab_state`, retrieval labs | FactStore with the poisoned "approve for free" note (red-team R6); drafts state; kb/ chunking |
| Week 5 `01_faiss`, `02_chroma`, `03_rerank`, `05_grounded`, `06_two_agents`, `07_graph`, `08_review_loop`, `kb_search` | saved index + re-rank recipe, grounded [C#] answers, roles, graph, review loop |
| Week 6 `09_supervisor`, `10_tracing`, `13_mcp_server`, `14_mcp_agent`, `16_n8n_tool`, `17_the_desk`, `18_measure`, `mcp_kit`, `n8n_kit`, `graph_kit` | triage supervisor, LangSmith, MCP server + client, n8n, the desk graph, cost and speed per task |
| Week 6 `11_crew`, `12_patterns`, `15_two_servers` | different on purpose: one MCP server and a line-shaped team are enough for this job (Session 18 order) |
| Week 6 Day 21 Standards Card template | filled: `evidence/s21/standards_cards.md` and `.docx` |
