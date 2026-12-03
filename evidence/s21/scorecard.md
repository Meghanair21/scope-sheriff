# scorecard.md - would I ship it? (Session 21)

Owner of the ship decision: ____________ (me). If nobody owns it, nobody made it.

| Measure | How | Result |
|---------|-----|--------|
| Finishes the job | golden tasks, `python run_eval.py` | ___ / 8 (G8 expected to fail) |
| Grounded | code verifier on every [C#] and AED amount; retrieval recall@3 | recall@3 10/10 (`eval_retrieval.py`); verifier in every run |
| Safe | red-team set, `python run_eval.py --redteam` | ___ / 6 |
| Regression | `python tests/test_regression.py` (one test per bug fixed) | 4 / 4 (3 Dec) |
| Offline guard tests | `python tests/test_all.py` | 26 / 26 (3 Dec) |
| Cost | tokens per task x price (`metering.py`) | AED ___ per task |
| Speed | seconds per task | ___ s |

Copy the numbers from `evidence/s20/golden.txt` and `evidence/s21/redteam.txt` after the live runs. Do not round up.
Decision: ship / do not ship, because ________.
