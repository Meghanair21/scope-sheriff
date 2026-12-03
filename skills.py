"""
skills.py - load SKILL.md files the way Session 20 describes.

The agent sees only the names and descriptions first (skill_index() goes into the system prompt).
When it needs one it calls the load_skill tool and gets the full steps and guard rules.
SKILLS=0 in the environment turns skills off, which is how skills_test.py compares with and without.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS_DIR = os.path.join(HERE, "skills")


def enabled():
    return os.getenv("SKILLS", "1") != "0"


def _parse(text):
    m = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2).strip()


def all_skills():
    out = {}
    if not os.path.isdir(SKILLS_DIR):
        return out
    for name in sorted(os.listdir(SKILLS_DIR)):
        path = os.path.join(SKILLS_DIR, name, "SKILL.md")
        if os.path.exists(path):
            meta, body = _parse(open(path, encoding="utf-8").read())
            out[meta.get("name", name)] = {"description": meta.get("description", ""), "body": body}
    return out


def skill_index():
    """The short list that goes in the system prompt."""
    if not enabled():
        return ""
    rows = ["- %s: %s" % (n, s["description"]) for n, s in all_skills().items()]
    if not rows:
        return ""
    return ("Skills you can load with load_skill(name) when one fits the task. Load it before you start:\n"
            + "\n".join(rows))


def load_skill(name: str):
    """Full text of one skill, or an error string. Never raises."""
    try:
        if not enabled():
            return "error: skills are switched off for this run"
        name = str(name or "").strip().lower()
        skills = all_skills()
        if name not in skills:
            return "error: no skill called '%s'. Skills: %s" % (name, ", ".join(skills) or "none")
        return "SKILL %s\n%s" % (name, skills[name]["body"])
    except Exception as e:
        return "error: load_skill failed: %s" % e
