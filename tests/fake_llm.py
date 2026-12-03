"""A scripted stand-in for the LLM, same idea as the FakeClient in Week 3's test_kit.py.
chat() pops scripted replies for the agent, get_completion() pops strings for the supervisor / critic."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from utils.llm_client import ChatResult, ToolCall

_n = [0]


def call(name, **args):
    _n[0] += 1
    return ToolCall("c%d" % _n[0], name, args)


def say(text):
    return ChatResult(text, [], {"role": "assistant", "content": text})


def use(thought, *calls):
    return ChatResult(thought, list(calls), {"role": "assistant", "content": thought})


class FakeClient:
    def __init__(self, chats=(), completions=()):
        self.chats, self.completions = list(chats), list(completions)

    def chat(self, messages, tools=None, **kw):
        if not self.chats:
            raise AssertionError("the agent asked the model for more replies than the script has")
        return self.chats.pop(0)

    def get_completion(self, prompt, **kw):
        if not self.completions:
            raise AssertionError("an unexpected get_completion call")
        return self.completions.pop(0)
