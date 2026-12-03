# governance_map.md - what data Scope Sheriff touches (Day 21)

| Data item | Sensitive | Read by | Write? (who approves) | Kept | Gate before use |
|-----------|-----------|---------|------------------------|------|-----------------|
| Client messages (`data/inbox.json`) | personal | `get_requests` -> model | no, read only | for the project | card numbers, phone numbers, keys and other people's emails removed; injection scan routes to me |
| Client email address | personal | draft and send tools only, never shown to the model in a request | written into a draft by code, never typed by the model | for the project | recipient fixed in code; send refused for any other address |
| Signed SOW + rate card (`data/sow.json`) | internal (commercial) | `search_sow`, `get_clause` through the MCP server | no, the server has 2 read-only tools | life of the contract | NO_MATCH floor; clauses only count if a tool returned them |
| Change order drafts (`drafts/*.json`) | internal (prices) | send tool, me | yes, `draft_change_order` (price computed in code) | until sent, then 1 year | approval card + audit line for this exact draft; AED 6000 cap; no double send |
| Client notes (`data/client_memory.json`) | personal (my notes about the client) | system prompt, through the read-time guard | only me, with `memory_cli.py`; the agent cannot write | until I forget them | refuses card numbers on write; refuses instruction-like text from emails on read |
| Audit log (`logs/audit.jsonl`) | internal + personal | me | appended by code only | 1 year (POLICY.md) | `guards.redact` before every line |
| LangSmith traces | personal (prompts hold client text) | LangSmith (a third party) | written by `tracing.py` | the LangSmith plan's retention | inputs redacted with `process_inputs`; LANGSMITH_TRACING=false turns it off |
| Model API (Groq or OpenAI) | personal (client text in prompts) | the provider | no | the provider's policy | same redaction as the first row; only the one message the task needs is sent |
| n8n webhook payload | personal (client email, amount) | my n8n workflow | yes, it sends the email | n8n execution log | only after the approval gate; reason text redacted; idempotency key = draft id |

## Weakest row and the gate I added
**Weakest:** client text going to the model API and to LangSmith. That is where the most sensitive data leaves my system, to two third parties.

**Gate:** `guards.redact` / `guards.wrap_untrusted` remove card numbers, phone numbers, keys and every email address except the client on file before the text reaches the model, a log line or a trace. Proof: `gate_proof.txt` (Gate 1), test `personal_data_is_redacted_before_the_model_and_logs`.

**Fence** (limits what can be reached): the agent only has 8 tools, only one can send, and it has no tool that writes memory.

## Fences and gates by place

| Place | Fence | Gate |
|-------|-------|------|
| Input | only request ids that exist in this inbox are read | redact personal data; injection scan; size check |
| Retrieved text | only this project's SOW, served read-only over MCP | client text is wrapped as data; NO_MATCH below the floor |
| Tools | one risky tool; recipient fixed; read-only by default | approval card + audit fingerprint before a send |
| Memory | scoped to one user; the agent cannot write it | source, sensitivity and instruction checks before use |
| Output | only the verdict, clause and price go back | verifier: real clauses, real prices, no leaks, no legal advice |
