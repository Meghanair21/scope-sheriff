"""
eval_retrieval.py - recall@1 and recall@3 on 10 client-style questions (no key needed).

Each task: a question, the clause and kb/ file the answer must come from, and a phrase it must contain.
BEFORE: plain word overlap (count shared words, no synonyms).
AFTER : what search_sow uses now - BM25 weighting + a synonym list + a saved index.
        (Clients say "Arabic" and "pay by card", the contract says "languages" and "payment gateways".)

    python eval_retrieval.py            prints both tables, writes evidence/s20/before_after/retrieval_*.txt
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

for _s in (sys.stdout, sys.stderr):                   # Windows: print any character, never crash on one
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, HERE)
import retrieval


def run(name, ranker):
    tasks = json.load(open(os.path.join(HERE, "retrieval_tasks.json")))
    lines, hit1, hit3 = [], 0, 0
    for t in tasks:
        hits = [c for s, c in ranker(t["question"]) if s > 0][:3]
        top3 = [c["id"] for c in hits]
        # Session 13 golden retrieval task: the right clause, from the right kb/ file, containing the phrase
        good = [c for c in hits if c["id"] == t["expected"] and c["source"].startswith(t.get("file", ""))
                and t.get("phrase", "").lower() in c["text"].lower()]
        h1, h3 = bool(good) and hits[0] is good[0], bool(good)
        hit1 += h1
        hit3 += h3
        lines.append("%-4s %-50s want %-4s (%s) got %-16s %s" % (t["id"], t["question"][:50], t["expected"],
                                                              t.get("file", "?").replace("kb/", ""), ",".join(top3) or "-",
                                                              "HIT" if h3 else "MISS"))
    n = len(tasks)
    lines.append("recall@1 = %d/%d   recall@3 = %d/%d" % (hit1, n, hit3, n))
    return "%s\n%s\n%s" % (name, "-" * 90, "\n".join(lines)), hit3


if __name__ == "__main__":
    before, b3 = run("BEFORE: plain word overlap, no synonyms", retrieval.plain_overlap)
    after, a3 = run("AFTER: BM25 + synonyms + saved index (what search_sow uses)", retrieval.bm25)
    print(before + "\n\n" + after)
    out = os.path.join(HERE, "evidence", "s20", "before_after")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "retrieval_before.txt"), "w", encoding="utf-8").write("# python eval_retrieval.py\n" + before + "\n")
    open(os.path.join(out, "retrieval_after.txt"), "w", encoding="utf-8").write("# python eval_retrieval.py\n" + after + "\n")
