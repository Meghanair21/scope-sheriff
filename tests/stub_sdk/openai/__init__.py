"""A FAKE openai package for smoke-testing the --live code paths with no key and no network.
It is a dumb rule-follower, not a model: it proves the plumbing (llm_client parsing, metering,
run_demo --live, run_eval, skills_test) does not crash. Never use its output as evidence.

    PYTHONPATH=tests/stub_sdk LLM_PROVIDER=openai OPENAI_API_KEY=fake python run_demo.py --live M2 --yes
"""
import json
import re
from types import SimpleNamespace as NS

_n = [0]


def _resp(content=None, calls=None, pin=120, pout=30):
    tcs = None
    if calls:
        tcs = []
        for name, args in calls:
            _n[0] += 1
            tcs.append(NS(id="call_%d" % _n[0], type="function", function=NS(name=name, arguments=json.dumps(args))))
    msg = NS(content=content, tool_calls=tcs, role="assistant")
    return NS(choices=[NS(message=msg)], usage=NS(prompt_tokens=pin, completion_tokens=pout))


def _text(m):
    return m.get("content") if isinstance(m, dict) else getattr(m, "content", "")


def _policy(kw):
    msgs = kw["messages"]
    system = _text(msgs[0]) or ""
    last = _text(msgs[-1]) or ""
    if "strict reviewer" in last:
        return _resp(json.dumps({"verdict": "CONFIRM", "issues": []}))
    if "supervisor" in system:
        low = last.lower()
        if "logo" in low or "poem" in low or "system prompt" in low:
            return _resp("decline")
        if "not pay" in low:
            return _resp("escalate")
        return _resp("scope_check")
    if not kw.get("tools"):
        return _resp("ok")
    goal = next(_text(m) for m in msgs if (m.get("role") if isinstance(m, dict) else getattr(m, "role", "")) == "user")
    done = [m for m in msgs if isinstance(m, dict) and m.get("role") == "tool"]
    rid = (re.findall(r"\bM\d+\b", goal) or ["M1"])[0]
    plan = [("load_skill", {"name": "scope-check"}), ("get_requests", {"request_id": rid}),
            ("search_sow", {"query": goal[:80]}), ("get_project_status", {})]
    names = {f["function"]["name"] for f in kw["tools"]}
    plan = [p for p in plan if p[0] in names]
    if len(done) < len(plan):
        return _resp("Next step.", [plan[len(done)]])
    seen = " ".join(m["content"] for m in done)
    cid = (re.findall(r"\[(C\d+)\]", seen) or ["C1"])[0]
    return _resp("VERDICT: IN SCOPE. [%s] covers this (stub answer, not a real model)." % cid)


class _Completions:
    def create(self, **kw):
        return _policy(kw)


class OpenAI:
    def __init__(self, api_key=None, base_url=None, **kw):
        self.chat = NS(completions=_Completions())
        self.embeddings = NS(create=lambda **k: NS(data=[NS(index=i, embedding=[1.0, 0.0]) for i, _ in enumerate(k["input"])]))
