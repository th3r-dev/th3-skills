"""UserPromptSubmit hook: have the agent teach the exact words for a rough work request.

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
    "th3-skills prompt-brief. Ignore this note only for a question, a reply, or a request that names the exact place, "
    "change and result. Any other request is rough (typos, feelings, missing parts, \"write a prompt\"). For those: "
    f"1. Read {SKILL} before any other tool. "
    "2. Do the work from the user's own words, with no brief for yourself. Ask first only if two readings would build "
    "different things. "
    "3. End your final message with \"Read as\" (one line), \"Words to know\" (up to 3 exact terms) and \"Say it next "
    "time\" (their request using them). "
    "\"Write a prompt\": the brief is the work. "
    "Keep every \"not\", number and name. Add no features. The user's instructions win."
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
