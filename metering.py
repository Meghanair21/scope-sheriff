"""
metering.py - count tokens and money for every model call, plus a token budget per run.

MeteredClient is the course LLMClient with one change: after every call it adds up the tokens the
provider reports. That gives "cost per run" for the business-impact slide and the eval report.

Prices are per 1 million tokens, in USD. Check your provider's price page and set PRICE_IN / PRICE_OUT
in .env if yours differ. Groq's free tier costs nothing, but I still report what the paid price would be.
"""
import os
import time

from utils.llm_client import LLMClient, ChatResult

USD_TO_AED = 3.6725          # the dirham is pegged to the dollar

# USD per 1M tokens (input, output). Verify before quoting: these change.
PRICES = {
    "gpt-4o-mini": (0.15, 0.60),                  # from the course llm_client header
    "openai/gpt-oss-120b": (0.15, 0.60),          # Groq, replaced llama-3.3-70b-versatile (shut down 16 Aug 2026)
    "openai/gpt-oss-20b": (0.075, 0.30),          # Groq, smaller and cheaper
}

TOKEN_BUDGET = int(os.getenv("TOKEN_BUDGET_PER_RUN", "30000"))


class MeteredClient(LLMClient):
    def __init__(self, provider=None):
        super().__init__(provider)
        self.reset()

    def reset(self):
        self.calls, self.tokens_in, self.tokens_out = 0, 0, 0

    def _create(self, **kwargs):
        # gpt-oss models on Groq think before they answer, and the thinking counts toward max_tokens.
        # Keep the thinking short and leave room, or the answer comes back empty.
        if "gpt-oss" in str(kwargs.get("model", "")):
            kwargs["max_tokens"] = max(int(kwargs.get("max_tokens") or 0), 2000)
            if not getattr(self, "_no_effort", False):
                kwargs.setdefault("reasoning_effort", os.getenv("LLM_REASONING_EFFORT", "low"))
        try:
            resp = super()._create(**kwargs)
        except Exception as e:
            if "reasoning_effort" in kwargs and "reasoning" in str(e).lower():
                self._no_effort = True                   # this model or provider does not take it
                kwargs.pop("reasoning_effort")
                resp = super()._create(**kwargs)
            else:
                raise
        u = getattr(resp, "usage", None)
        self.calls += 1
        self.tokens_in += int(getattr(u, "prompt_tokens", 0) or 0)
        self.tokens_out += int(getattr(u, "completion_tokens", 0) or 0)
        return resp

    def over_budget(self):
        return self.tokens_in + self.tokens_out >= TOKEN_BUDGET

    # token budget (Session 20 "limits"): once a run has used its tokens, stop asking the model.
    def chat(self, messages, tools=None, **kw):
        if self.over_budget():
            return ChatResult("Stopped: the token budget for this run is used up.", [],
                              {"role": "assistant", "content": "Stopped: token budget used up."})
        last, msgs = None, messages
        for wait in (0, 2, 5):                           # a 429 or a malformed tool call: try twice more
            if wait:
                time.sleep(wait)
            try:
                return super().chat(msgs, tools=tools, **kw)
            except NotImplementedError:
                raise
            except Exception as e:
                last, text = e, str(e)
                print("[model] call failed (%s: %s)%s" % (type(e).__name__, text[:300], ", retrying" if wait < 5 else ""))
                if "tool call validation" in text.lower() or "tool_use_failed" in text.lower():
                    # Seen live with gpt-oss on Groq: it calls a tool that does not exist (or with bad arguments)
                    # and Groq rejects the whole reply. Sending the same request again fails the same way, so the
                    # retry says which tools exist and samples a little differently. The agent's own history is
                    # not changed.
                    names = ", ".join(t["function"]["name"] for t in (tools or []))
                    msgs = list(messages) + [{"role": "user", "content":
                            "Your last reply was rejected: it called a tool that does not exist or gave it bad "
                            "arguments. The ONLY tools are: %s. Call one of those with the arguments it lists, "
                            "or give your final answer." % names}]
                    kw["temperature"] = 0.4
        # never crash the desk: the answer has no VERDICT line, so the verifier marks the run unverified
        return ChatResult("Stopped: the model call kept failing (%s)." % type(last).__name__, [],
                          {"role": "assistant", "content": "Stopped: model call failed."})

    def get_completion(self, prompt, **kw):
        if self.over_budget():
            return "REVISE: token budget used up"        # the critic reads REVISE, the supervisor sends it to a human
        out = super().get_completion(prompt, **kw)       # the course client returns None on an error
        if out is None:
            return "REVISE: the model call failed"       # fail closed: critic -> REVISE, supervisor -> escalate
        return out

    def snapshot(self):
        return {"calls": self.calls, "tokens_in": self.tokens_in, "tokens_out": self.tokens_out}


def price_for(model):
    pin, pout = PRICES.get(model, (None, None))
    if os.getenv("PRICE_IN"):
        pin = float(os.getenv("PRICE_IN"))
    if os.getenv("PRICE_OUT"):
        pout = float(os.getenv("PRICE_OUT"))
    return pin, pout


def cost(tokens_in, tokens_out, model):
    """(usd, aed) or (None, None) if I do not know the price for this model."""
    pin, pout = price_for(model)
    if pin is None or pout is None:
        return None, None
    usd = tokens_in / 1e6 * pin + tokens_out / 1e6 * pout
    return round(usd, 6), round(usd * USD_TO_AED, 5)
