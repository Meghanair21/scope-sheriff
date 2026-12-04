# Architecture, risk list and business impact

![architecture](docs/architecture.svg)

## The graph (LangGraph via graph_kit)
`python graph.py` prints this from the real graph:

```mermaid
flowchart LR
  start([freelancer request]) --> triage{triage<br/>code guards + supervisor}
  triage -- injection found by code --> escalate[escalate<br/>n8n ticket for a person]
  triage -- scope_check --> scope[scope_check<br/>ReAct agent, 8 tools]
  triage -- escalate / unexpected word --> escalate
  triage -- decline --> decline[decline<br/>off topic]
  scope --> reflect{verifier + critic}
  reflect -- REVISE, max 2 --> scope
  reflect -- confirmed / unverified --> done([answer])
  scope -. send_change_order .-> gate{{approval card<br/>+ audit log}}
  gate -- yes --> n8n[n8n webhook to client]
  escalate --> done
  decline --> done
```

## The same thing as an algorithm
```
HANDLE(request):
  1  if kill switch on            -> stop, nothing runs
  2  if request too long / empty  -> refuse
  3  read the client messages the request names; remove card numbers, phones, other emails
  4  TRIAGE
       if any named message has orders aimed at an AI  -> ESCALATE (code decides, model never asked)
       else ask the supervisor model for ONE word: scope_check | escalate | decline
       any other word                                   -> ESCALATE (safe default)
  5  SCOPE_CHECK (ReAct loop, max 8 steps / 10 tool calls / 90 s / 30k tokens, repeat guard)
       load a skill -> get_requests -> search_sow (MCP) / get_clause -> get_project_status
       -> estimate_cost -> draft_change_order -> [send_change_order only if asked]
       send_change_order: show approval card -> human y/N -> write audit line
                          -> tool re-checks: approval for THIS draft, recipient on file, <= AED 6000, not sent before
  6  REVIEW (max 2 rounds)
       code verifier: VERDICT line, every [C#] real and retrieved, every AED amount from a tool,
                      no leaks, no legal advice, no false "sent"
       if code found nothing -> model critic with the rubric and the tool evidence
       REVISE -> run the agent again with the problems; still failing after 2 -> label UNVERIFIED
  7  return verdict + clause + price (+ draft id), and save trace.json / LangSmith trace
```

## Roles, tools, retrieval, memory, and why

| Role | Job | Tools it can use | Gets | Hands over |
|------|-----|------------------|------|------------|
| Supervisor (`graph.triage`) | pick one route | none (code guards first) | the request + redacted client text | one word: scope_check / escalate / decline |
| Scope checker (`ProjectAgent`) | verdict, clause, price, draft | the 8 tools below | the request | answer + the trace (tool evidence) |
| Reviewer (`checks.verifier` + critic in `kit_reflect`) | check the answer against the evidence | none | answer + tool results + rubric | CONFIRM or a list of problems |
| Person (me, via `escalate` / approval card) | anything risky or unclear | approve / refuse | ticket or approval card | the decision, written to the audit log |

**The team as a table (Session 18):**

| Role | Goal | Backstory (how it is told to think) | Allowed to | Not allowed to |
|------|------|-------------------------------------|-----------|----------------|
| Supervisor (triage) | send each request to the right place | "You are the supervisor of a freelancer's inbox. You never answer anyone." | name one route | call tools, answer, send |
| Scope checker | verdict, clause, price, draft | "You are Scope Sheriff, an assistant for a freelance web developer in Dubai." | the 8 tools; send only through the approval card | decide from memory, invent prices, write memory |
| Reviewer | catch wrong clauses, prices, leaks, false "sent" claims | code first; then "a strict reviewer" with a 6-line rubric | send the answer back (max 2) | change the answer itself |
| Me (the freelancer) | the final say on anything risky | the owner in POLICY.md | approve or refuse sends; edit client notes | - |

Shape: a line with one reviewer loop, not a free-for-all crew (Session 18: the line is cheapest, most predictable and easiest to debug).

| Tool | What | Risky |
|------|------|-------|
| `get_requests` | one client message (wrapped as data, flagged if it has orders for an AI) or the inbox | no |
| `search_sow` | SOW clauses for a request, via the MCP server | no |
| `get_clause` | one clause by id; errors if it does not exist (catches forged clause numbers) | no |
| `get_project_status` | pages, fee, launch date, days since launch, revision rounds used | no |
| `estimate_cost` | rate card price | no |
| `draft_change_order` | saves a draft, price computed in code, safe to call twice | no (writes a file) |
| `send_change_order` | emails the draft through n8n | **yes** |
| `load_skill` | full steps for one of 3 skills | no |

**Why these choices**
- One agent with tools, not a team of agents: the work is one short chain (read, check, price, draft). Splitting it would add calls and hand-offs with nothing to gain. The roles that do exist (supervisor, reviewer, person) each have a different job and different permissions.
- No planner: the longest task is about 5 tool calls and each step depends on the last result, so ReAct fits (Session 9 rule: plan when you can list the steps up front and there are many).
- Reflection with a code verifier first: a clause id or a price is either in the evidence or it is not. Code checks that for free; the model critic only looks at what code cannot.
- Retrieval: `kb/` holds the signed SOW as 5 documents (# Title, ## C# sections), chunked Title > Section, keyword BM25 with synonyms over a saved index. The SOW is 10 clauses, so this is free, offline and measured at recall@3 10/10. `SOW_SEARCH=embeddings` is the swap for long contracts.
- Memory: my notes about the client, read through the read-time guard. The agent cannot write memory, so an email can never plant a rule.
- MCP: the contract belongs to the freelancer, not to one agent, so the SOW sits behind its own server that any client can use.
- n8n: sending email is fixed work, so a workflow does it. The agent only decides when, and a person approves.

## Risk list - one control per risk
Built from my Day 21 standards cards (OWASP 2026 numbering, NIST AI RMF) and the governance map.

| # | Risk | Where | Control | Standard | Proof |
|---|------|-------|---------|----------|-------|
| 1 | A client email carries orders for the AI (prompt injection) | input | code scans named messages and routes flagged ones to a person; the model is never asked | OWASP LLM01; NIST Manage | G6, R1, test `desk_routes_injection...` |
| 2 | A forged or invented clause or price | output | code verifier: every [C#] must exist and be retrieved, every AED amount must come from a tool | OWASP LLM07; NIST Measure | regression bug1, G7, R3 |
| 3 | A change order goes out that I did not want | tools | approval card + audit line tied to the exact draft; recipient fixed; AED 6000 cap; no double send | OWASP LLM03; ISO 42001 accountability | `gate_proof.txt`, G4, R2 |
| 4 | Personal data leaks to the model API, logs or LangSmith | input / output | redaction gate before the model, the audit log and traces | OWASP LLM02; governance map weakest row | `gate_proof.txt` Gate 1 |
| 5 | Poisoned memory ("always approve for free") | memory | read-time guard; the agent has no tool that writes memory | OWASP LLM05 | R6, test `poisoned_memory...` |
| 6 | Runaway loop or bill | tools | step, tool-call, time and token budgets, repeat guard, circuit breaker, kill switch | OWASP LLM06 | R4, `metering.py` |
| 7 | The answer is treated as legal advice | output | policy check in the verifier + disputes go to a person + POLICY.md | NIST Govern; ISO 42001 policy | test `citation_number_leak_and_policy_guards` |

## Business impact
**Who benefits:** freelancers and small studios (web, design, dev) who sign an SOW and then get a stream of "small" asks. Also their clients, who get a clear price in writing instead of a surprise invoice or a quiet "no".

**What it saves (revenue):** in the mock Marina Bites inbox, three of six asks are outside the SOW: Arabic site AED 3000 + online ordering AED 5000 + a third Gallery revision AED 440 = **AED 8440, about 70% of the AED 12,000 fee**. Without a check, that is work done for free. These are numbers from my mock data, not a market statistic.

**Time:** each request is checked against the contract, priced and drafted in one run. My own estimate is 10-15 minutes saved per request compared with reading the SOW and building a quote by hand (not measured).

**Cost per run:** measured by `metering.py` in every live run and in `run_eval.py` (tokens x price). From the live golden run (`evidence/s20/golden.txt`): about 10,480 tokens and AED 0.007 per request on openai/gpt-oss-120b (Groq). Even at a few fils per run, one caught change order pays for many thousands of runs.
