"""
retrieval.py - search over the signed SOW (Module 4/5 pattern, sized for a contract).

Knowledge base: kb/ holds 5 markdown documents (# Title, ## C# Section), the signed SOW split by topic.
Chunks: one per ## section (Title > Section chunker), each keeps its clause id and "file > Title > Section"
        source, so every answer can cite [C#]. data/sow.json keeps the same clauses for the citation check.
Index:  BM25 keyword scores + a small synonym list (clients say "Arabic", the contract says "languages").
        Saved to data/sow_index.json and rebuilt only when sow.json changes.
Floor:  MIN_SCORE. Below it the search says NO_MATCH, so the agent says it does not know
        instead of quoting the closest clause anyway.
Optional: SOW_SEARCH=embeddings uses OpenAI embeddings for step 1 and re-ranks with keywords
        (0.75 vector + 0.25 keyword, the Week 5 kb_search recipe). Needs OPENAI_API_KEY.

I chose keywords as the default on purpose: the SOW is 10 clauses, it costs nothing, it runs offline,
and the retrieval tasks (eval_retrieval.py) show it finds the right clause. Embeddings are the swap
when the contracts get long.
"""
import hashlib
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SOW_PATH = os.path.join(HERE, "data", "sow.json")
KB_DIR = os.path.join(HERE, "kb")            # 5 documents, # Title + ## C# sections (Session 13)
INDEX_PATH = os.path.join(HERE, "data", "sow_index.json")
MIN_SCORE = 1.0

STOP = set("a an the is are was were be been to of in on for and or it its my i me do does did can could how what "
           "when where which who with at by from this that there their your you we our if as will would should may "
           "might any some up out so than then them they have has had get got please just again also all us "
           "client clients request requests process check scope sow".split())

# clients and contracts use different words for the same thing
SYNONYMS = {
    "arabic": "languages language", "translate": "languages language", "translation": "languages language",
    "french": "languages language", "bilingual": "languages language",
    "pay": "payment gateways", "card": "payment gateways", "checkout": "payment gateways ordering",
    "order": "ordering", "orders": "ordering", "delivery": "ordering",
    "booking": "booking table", "reservation": "booking table",
    "revision": "revisions rounds", "redo": "revisions rounds", "change": "revisions",
    "layout": "revisions design", "colour": "revisions design", "color": "revisions design", "redesign": "revisions design",
    "bug": "bug fixes support", "broken": "bug fixes support", "stopped": "bug fixes support", "fix": "bug fixes",
    "crash": "bug fixes support", "error": "bug fixes support",
    "email": "contact form", "emails": "contact form",
    "text": "content copywriting", "copy": "copywriting content", "photos": "photography content", "pictures": "photography content",
    "domain": "hosting domain", "server": "hosting", "dns": "hosting domain",
    "deadline": "timeline delivery", "late": "timeline delivery", "weeks": "timeline",
    "invoice": "payment fee", "deposit": "payment fee",
    "page": "pages", "pages": "page",
}


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", str(text).lower()) if w not in STOP]


def expand(query_words):
    out = list(query_words)
    for w in query_words:
        out += words(SYNONYMS.get(w, ""))
    return out


def kb_files():
    return sorted(os.path.join(KB_DIR, f) for f in os.listdir(KB_DIR) if f.endswith(".md")) if os.path.isdir(KB_DIR) else []


def load_chunks():
    """Title > Section chunker (Session 13): one chunk per '## C# Name' section of each kb/*.md document.
    The clause id in the heading is what the agent cites. Falls back to data/sow.json if kb/ is missing."""
    chunks = []
    for path in kb_files():
        doc_title, section = "", None
        for line in open(path, encoding="utf-8").read().splitlines():
            if line.startswith("# "):
                doc_title = line[2:].strip()
            elif line.startswith("## "):
                head = line[3:].strip()
                m = re.match(r"(C\d+)\s+(.*)", head)
                section = {"id": m.group(1), "title": m.group(2), "text": "",
                           "source": "kb/%s > %s > %s" % (os.path.basename(path), doc_title, m.group(2))} if m else None
                if section:
                    chunks.append(section)
            elif section is not None and line.strip():
                section["text"] = (section["text"] + " " + line.strip()).strip()
    if chunks:
        return sorted(chunks, key=lambda c: int(c["id"][1:]))
    sow = json.load(open(SOW_PATH, encoding="utf-8"))
    return [{"id": c["id"], "title": c["title"], "text": c["text"],
             "source": "sow.json > %s > %s" % (c["id"], c["title"])} for c in sow["clauses"]]


def _sow_hash():
    """Changes when any kb/ document (or sow.json) changes, so the saved index is rebuilt."""
    h = hashlib.sha1()
    for path in kb_files() + [SOW_PATH]:
        h.update(open(path, "rb").read())
    return h.hexdigest()[:12]


def build_index(path=INDEX_PATH):
    chunks = load_chunks()
    docs = [words(c["title"] + " " + c["text"]) for c in chunks]
    df = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    index = {"sow_hash": _sow_hash(), "chunks": chunks, "docs": docs, "df": df,
             "avg_len": sum(len(d) for d in docs) / max(len(docs), 1)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f)
    return index


_INDEX = None


def get_index():
    """Load the saved index, rebuild it if the SOW changed (or it is missing)."""
    global _INDEX
    if _INDEX is None:
        try:
            idx = json.load(open(INDEX_PATH, encoding="utf-8"))
            _INDEX = idx if idx.get("sow_hash") == _sow_hash() else build_index()
        except (OSError, ValueError):
            _INDEX = build_index()
    return _INDEX


def bm25(query, use_synonyms=True, k1=1.4, b=0.75):
    """[(score, chunk)] best first."""
    idx = get_index()
    q = words(query)
    if use_synonyms:
        q = expand(q)
    n = len(idx["docs"])
    out = []
    for chunk, doc in zip(idx["chunks"], idx["docs"]):
        s = 0.0
        for w in set(q):
            tf = doc.count(w)
            if not tf:
                continue
            idf = math.log(1 + (n - idx["df"][w] + 0.5) / (idx["df"][w] + 0.5))
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(doc) / idx["avg_len"]))
        out.append((round(s, 3), chunk))
    out.sort(key=lambda x: (-x[0], int(x[1]["id"][1:])))
    return out


def plain_overlap(query):
    """The 'before' version: count shared words, no synonyms, no weighting. Kept for eval_retrieval.py."""
    q = set(words(query))
    out = [(len(q & set(words(c["title"] + " " + c["text"]))), c) for c in get_index()["chunks"]]
    out.sort(key=lambda x: (-x[0], int(x[1]["id"][1:])))
    return out


_VECS = None


def embeddings_rerank(query, weight=0.25):
    """Optional: OpenAI embeddings for meaning, keyword score mixed in for exact words."""
    global _VECS
    from utils.llm_client import LLMClient
    client = LLMClient(provider="openai")
    chunks = get_index()["chunks"]
    if _VECS is None:
        _VECS = client.embed([c["title"] + ": " + c["text"] for c in chunks])
    qv = client.embed(query)[0]

    def cos(a, b):
        na = math.sqrt(sum(x * x for x in a)) or 1
        nb = math.sqrt(sum(x * x for x in b)) or 1
        return sum(x * y for x, y in zip(a, b)) / (na * nb)

    kw = {c["id"]: s for s, c in bm25(query)}
    top = max(kw.values()) or 1
    mixed = [((1 - weight) * cos(qv, v) + weight * kw[c["id"]] / top, c) for v, c in zip(_VECS, chunks)]
    mixed.sort(key=lambda x: -x[0])
    return [(round(s * 10, 3), c) for s, c in mixed]       # x10 so MIN_SCORE means roughly the same


def search(query, top_k=3):
    """Text for the agent: '[C2] Revisions: ...' lines, or NO_MATCH. Never raises."""
    try:
        if not isinstance(query, str) or not query.strip():
            return "error: query must be a non-empty string"
        if len(query) > 500:
            return "error: query is too long (500 characters max)"
        try:
            k = max(1, min(int(top_k or 3), 5))
        except (TypeError, ValueError):
            k = 3
        mode = os.getenv("SOW_SEARCH", "keyword").lower()
        ranked = None
        if mode == "embeddings":
            try:
                ranked = embeddings_rerank(query)
            except Exception as e:                            # no key / no network -> keywords still work
                print("[retrieval] embeddings failed (%s), using keyword search" % type(e).__name__)
        ranked = ranked or bm25(query)
        hits = [(s, c) for s, c in ranked if s >= MIN_SCORE][:k]
        if not hits:
            return "NO_MATCH: nothing in the SOW covers this. Say you do not know and ask the freelancer."
        return "\n".join("[%s] %s: %s" % (c["id"], c["title"], c["text"]) for s, c in hits)
    except Exception as e:
        return "error: search failed: %s" % e


def get_clause(clause_id):
    """One clause by id. Used when a client quotes a clause number."""
    try:
        cid = str(clause_id or "").strip().upper().strip("[]")
        for c in get_index()["chunks"]:
            if c["id"] == cid:
                return "[%s] %s: %s" % (c["id"], c["title"], c["text"])
        ids = ", ".join(c["id"] for c in get_index()["chunks"])
        return "error: there is no clause '%s' in this SOW. Clause ids are %s." % (clause_id, ids)
    except Exception as e:
        return "error: get_clause failed: %s" % e
