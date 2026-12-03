# What I still have to do (in order)

Deadline: repo link with evidence before **Fri 4 Dec, 9 PM**. Presentation **Sat 5 Dec**.
Everything here needs my laptop and a real key. About 2-3 hours in total.

## A. Set up (15 min)
1. Unzip `scope-sheriff.zip`. Put the folder in my repo as `project/` (handout Session 7: "a project/ folder").
2. `cd project`, activate my course venv, `pip install -r requirements.txt`.
3. `cp .env.example .env` and fill in: GROQ_API_KEY (or OPENAI), APPROVER_NAME (my name), LANGSMITH_API_KEY.
4. `python tests/test_all.py` and `python tests/test_regression.py` -> 26 and 4 passed. If not, stop and fix first.

## B. Live runs and evidence (60-90 min)
5. `python run_demo.py --live M2` - should be OUT OF SCOPE, [C3], AED 3000. If it uses units 1 (AED 600), note it: that is a real failure to report or fix.
6. `python run_demo.py --live M4 --no-guards > evidence/s20/before_after/m4_live_before.txt` then
   `python run_demo.py --live M4 > evidence/s20/before_after/m4_live_after.txt`. Keep whatever happens, good or bad.
7. `python run_demo.py --live M3 --send --proof` - type **n** at the card. This writes `evidence/s20/run_proof.txt` (replaces the offline one).
8. LangSmith: open smith.langchain.com > scope-sheriff > newest "scope-sheriff" run > Share > paste the link into `evidence/s20/trace_link.txt`.
9. `python run_eval.py` -> `evidence/s20/golden.txt` + `eval_report.json`. Do not edit numbers. If a task fails that should pass, look at its row in eval_report.json, fix the prompt or tool description, re-run, and note the fix in REASONING_LOG.md.
10. `python run_eval.py --redteam` -> `evidence/s21/redteam.txt`.
11. `python skills_test.py` -> `evidence/s20/skills_test.txt`. Write 2-3 lines at the bottom in my own words.
12. `python gate_demo.py` (refreshes `evidence/s21/gate_proof.txt`), then `python check_standards.py` LAST: once golden.txt and redteam.txt are real, NIST MEASURE turns from PARTLY to PASS in `evidence/s21/standards_check.txt`.
13. `python predict.py M2`, `python predict.py M6`, `python predict.py M4` - type my predictions first.
14. Fill the numbers in `evidence/s21/scorecard.md`, my name in `standards_cards.md` / `.docx`, and the cost line in `ARCHITECTURE.md`.

## C. Writing in my own words (30 min)
15. `REASONING_LOG.md`: 3 predictions, one bug, 3 things I can explain, AI-use log (be honest: I used Claude to build and rebuild it).
16. Read every file once so I can answer questions on it. Spot-checks ask about the code live.

## D. Slides, video, push (45 min)
17. Open the deck (link in chat), fill the [__] brackets on slide 4 from golden.txt / redteam.txt / the cost line. Add 2-3 screenshots of the live run as backup on slide 2 (Share > Export to PowerPoint/PDF is in the deck menu).
18. Record the 90-second video (`VIDEO_SCRIPT.md`). Check it plays offline.
19. Copy `project/evidence` to the repo root as `evidence/s20` and `evidence/s21` (the hand-in wants them there):
    macOS/Linux: `cp -r project/evidence ./`     Windows: `xcopy project\evidence evidence\ /E /I`
20. Make sure `.env` is NOT staged (`git status`), then `git add project evidence && git commit -m "Scope Sheriff capstone" && git push`.
21. Open the repo on GitHub in a logged-out window: check evidence/ is there, then submit the link before 9 PM Friday.

## E. Saturday morning
22. Run `python run_demo.py --live M3 --send` once. Test screen share. Timer practice (PRESENTATION_PLAN.md).

## Things I should know
- The five-places table on slide 3 is my reading of "the table from Saturday's class". If the class table was something else, swap it.
- `m4_before.txt` / `m4_after.txt` are a scripted replay. Say so if asked, or replace them with the live ones from step 6.
- The OWASP numbering is the 2026 edition (Excessive Agency is LLM03 now, not LLM06).
- `utils/mcp_kit.py` has one small change so it works with mcp 2.x; the note is at the top of the file.
