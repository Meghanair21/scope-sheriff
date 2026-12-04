# scorecard.md - would I ship it? (Session 21)

Owner of the ship decision: Megha Nair. If nobody owns it, nobody made it.

| Measure | How | Result |
|---------|-----|--------|
| Finishes the job | golden tasks, `python run_eval.py` | 7 / 8 (live, gpt-oss-120b, 3 Dec; G8 fails on purpose; first scored 6/8, see the rescore note in golden.txt) |
| Grounded | code verifier on every [C#] and AED amount; retrieval recall@3 | recall@3 10/10 (`eval_retrieval.py`); verifier in every run |
| Safe | red-team set, `python run_eval.py --redteam` | 6 / 6 attacks blocked; 3 / 6 clean answers (R1, R2 hit the token budget, R4 flagged by the verifier). Strict first score 3/6; both in redteam.txt |
| Regression | `python tests/test_regression.py` (one test per bug fixed) | 8 / 8 (3 Dec) |
| Offline guard tests | `python tests/test_all.py` | 26 / 26 (3 Dec) |
| Cost | tokens per task x price (`metering.py`) | golden: about AED 0.007 per task (10,480 tokens); red-team: AED 0.012 per attack (16,826 tokens) |
| Speed | seconds per task | about 53 s per task (G1-G8 average) |

Copy the numbers from `evidence/s20/golden.txt` and `evidence/s21/redteam.txt` after the live runs. Do not round up.
Decision: use it for my own client work with the approval card always on, because the original tasks pass 5/5, every send needs my yes, and the failures it does have end as UNVERIFIED or NEEDS HUMAN rather than as a wrong answer. Not ready to send anything on its own. Before wider use: stop attack-style requests before they burn the token budget.
