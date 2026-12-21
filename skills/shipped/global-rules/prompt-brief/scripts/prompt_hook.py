"""UserPromptSubmit hook: ask the agent to turn a rough work request into a brief first.

Reads the hook payload on stdin and prints additionalContext. The script skips only what is never a
work request; the agent judges the rest. It never blocks or edits the prompt, stores nothing, sends
nothing, and stays silent on any bad input.

  uv run --no-project python prompt_hook.py --selftest
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "SKILL.md"
OFF_SWITCHES = (".no-prompt-brief", ".no-global-rules")
MIN_CHARS = 12
SHORT_REPLY = re.compile(
    r"(yes|yep|yeah|ok|okay|sure|no|nope|go|go ahead|continue|keep going|do it|please|thanks|thank you|"
    r"looks good|lgtm|stop|approved?|"
    r"ได้|ได้เลย|โอเค|ตกลง|ต่อ|ต่อเลย|ทำต่อ|ทำต่อเลย|ทำเลย|ลุย|ลุยเลย|ไม่|ไม่ต้อง|หยุด|ขอบคุณ|ครับ|ค่ะ|คะ|นะ|"
    r"[\s,.!])+",
    re.IGNORECASE,
)
BRIEF = re.compile(r"^\W*goal\b.*^\W*done when\b", re.IGNORECASE | re.MULTILINE | re.DOTALL)
REMINDER = (
    f"th3-skills prompt-brief: {SKILL}. Ignore this for a question, a reply or a clear request. "
    "Otherwise read that file first, then follow it. "
    "Asked to write a prompt: only write it. "
    "Open request to design something new: no brief; the user's sentence plus facts. "
    "Rough or vague request: show the brief before the first edit, work in the same turn, repeat the brief in the "
    "final message. "
    "Always end with \"Words to know\" (up to 3 exact terms, what each controls) and \"Say it next time\" (their "
    "request using them). Ask first only when two readings would build different things. "
    "Keep every \"not\", number and name. Add no features. The user's own instructions win."
)


def is_work_candidate(prompt):
    """False only for text that can never be a rough work request."""
    text = prompt.strip()
    if len(text) < MIN_CHARS or text.startswith(("/", "<", "!", "#")):
        return False
    return not (SHORT_REPLY.fullmatch(text) or BRIEF.search(text))


def reply(payload, project):
    """The hook's JSON reply for one payload, or None to stay silent."""
    if not isinstance(payload, dict) or not isinstance(payload.get("prompt"), str):
        return None
    if any((project / name).exists() for name in OFF_SWITCHES):
        return None
    if not is_work_candidate(payload["prompt"]):
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": REMINDER}}


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        cwd = payload.get("cwd") if isinstance(payload, dict) else None
        out = reply(payload, Path(os.environ.get("CLAUDE_PROJECT_DIR") or cwd or "."))
    except (ValueError, OSError, TypeError):
        return
    if out:
        print(json.dumps(out))


def selftest():
    passes = (
        "make login page, not slop, button look weird",
        "ทำหน้า login ให้หน่อย ปุ่มมันดูแปลก ๆ",
        "แก้ navbar ให้ compact กว่านี้",
        "yes but make the header smaller and not blue",
        "fix it, goal is a faster page",
    )
    skips = (
        "", "   ", "fix it", "/plans build a login page", "! git status --short", "# remember this rule please",
        "<task-notification>agent finished</task-notification>",
        "yes, go ahead", "Ok continue please.", "ได้เลย ทำต่อเลยครับ",
        "**Goal:** a login page\n**Done when:** the test passes",
    )
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder)
        for prompt in passes:
            assert reply({"prompt": prompt}, project), prompt
        for prompt in skips:
            assert reply({"prompt": prompt}, project) is None, prompt
        for payload in ({}, [], None, {"prompt": None}, {"prompt": 3}):
            assert reply(payload, project) is None, payload
        for name in OFF_SWITCHES:
            switch = project / name
            switch.touch()
            assert reply({"prompt": passes[0]}, project) is None, name
            switch.unlink()
    assert SKILL.is_file()
    assert len(REMINDER.split()) < 120
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
