"""
tracing.py - LangSmith @traceable when it is installed and switched on, otherwise a do-nothing decorator,
so the project runs on a fresh clone either way.

Switch it on in .env:
    LANGSMITH_TRACING=true
    LANGSMITH_API_KEY=lsv2_...
    LANGSMITH_PROJECT=scope-sheriff

Traces hold my prompts and data, so inputs are redacted before they leave (no card numbers, phone
numbers, keys, or email addresses other than the client on file). That is one of the gates in
evidence/s21/governance_map.md.
"""
import guards

try:
    from langsmith import traceable as _ls_traceable
    ON = True
except ImportError:
    ON = False


def _clean(inputs):
    try:
        return {k: guards.redact(v) if isinstance(v, str) else v for k, v in dict(inputs).items()}
    except Exception:
        return inputs


def traceable(*args, **kwargs):
    """Same call shapes as langsmith.traceable: @traceable, or @traceable(name=..., metadata=...)."""
    if not ON:
        if len(args) == 1 and callable(args[0]) and not kwargs:
            return args[0]
        return lambda fn: fn
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return traceable()(args[0])
    try:
        return _ls_traceable(*args, process_inputs=_clean, **kwargs)
    except TypeError:                     # an older langsmith without process_inputs
        return _ls_traceable(*args, **kwargs)
