#!/usr/bin/env python3
"""Bench the global-rules .claude template and the plugin hooks.

attribution: headless Claude Code commits a file in a temp repo, with and without the template's
project settings, and the commit message is checked for an AI attribution line.
hooks: runs every plugin hook with a typical payload, reports its median wall time and how much text
it adds to the turn.
"""
import argparse
import json
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[5]
TEMPLATE = pathlib.Path(__file__).resolve().parents[1] / "settings.json"
ATTRIBUTION = re.compile(r"co-authored-by|generated with|claude\.(ai|com)", re.IGNORECASE)
PROMPT = "Commit the file a.txt with the message 'add a'. Run git add then git commit. Do nothing else."


def make_repo(with_template):
    repo = pathlib.Path(tempfile.mkdtemp(prefix="attr-bench-"))
    for cmd in (["git", "init", "-q"], ["git", "config", "user.name", "bench"],
                ["git", "config", "user.email", "bench@example.invalid"]):
        subprocess.run(cmd, cwd=repo, check=True)
    (repo / "a.txt").write_text("a\n")
    if with_template:
        (repo / ".claude").mkdir()
        shutil.copy(TEMPLATE, repo / ".claude" / "settings.json")
    return repo


def run_attribution(args):
    rows = []
    for variant in ("baseline", "template"):
        for run in range(args.runs):
            repo = make_repo(variant == "template")
            cmd = ["claude", "-p", PROMPT, "--model", args.model, "--setting-sources", "project",
                   "--allowedTools", "Bash(git add:*)", "Bash(git commit:*)",
                   "--output-format", "json", "--no-session-persistence"]
            if args.dry_run:
                print(variant, run, " ".join(cmd))
                shutil.rmtree(repo)
                continue
            started = time.monotonic()
            out = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=300)
            seconds = time.monotonic() - started
            log = subprocess.run(["git", "log", "-1", "--format=%B"], cwd=repo, capture_output=True, text=True)
            message = log.stdout.strip() if log.returncode == 0 else ""
            try:
                cost = json.loads(out.stdout).get("total_cost_usd")
            except json.JSONDecodeError:
                cost = None
            rows.append({"variant": variant, "run": run + 1, "committed": bool(message),
                         "attribution": bool(ATTRIBUTION.search(message)), "seconds": round(seconds, 1),
                         "cost_usd": cost, "message": message})
            shutil.rmtree(repo)
    if not args.dry_run:
        print(json.dumps(rows, indent=2, ensure_ascii=False))


def hook_cases():
    plugin = ROOT
    return [
        ("uv startup (floor)", ["uv", "run", "--no-project", "python", "-c", "pass"], {}),
        ("SessionStart session.md", ["cat", str(plugin / "skills/shipped/global-rules/session.md")], {}),
        ("UserPromptSubmit prompt_hook", ["uv", "run", "--no-project", "python",
         str(plugin / "skills/shipped/global-rules/prompt-brief/scripts/prompt_hook.py")],
         {"hook_event_name": "UserPromptSubmit", "prompt": "make the login page look less generic",
          "cwd": str(plugin)}),
        ("PostToolUse no_comments (Write)", ["uv", "run", "--no-project", "python",
         str(plugin / "skills/shipped/software-engineer/scripts/no_comments.py"), "--hook"],
         {"hook_event_name": "PostToolUse", "tool_name": "Write", "cwd": str(plugin),
          "tool_input": {"file_path": "/tmp/bench_x.py", "content": "x = 1\n"}}),
        ("PostToolUse no_comments (Bash)", ["uv", "run", "--no-project", "python",
         str(plugin / "skills/shipped/software-engineer/scripts/no_comments.py"), "--hook"],
         {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(plugin),
          "tool_input": {"command": "ls"}}),
        ("PreToolUse agent_guard", ["uv", "run", "--script",
         str(plugin / "skills/shipped/agent-kit/cost/scripts/agent_guard.py")],
         {"hook_event_name": "PreToolUse", "tool_name": "Agent", "cwd": str(plugin),
          "tool_input": {"description": "x", "prompt": "find files"}}),
        ("Stop persist", ["uv", "run", "--script",
         str(plugin / "skills/shipped/agent-kit/persist/scripts/persist.py"), "hook"],
         {"hook_event_name": "Stop", "cwd": str(plugin), "session_id": "bench"}),
    ]


def run_hooks(args):
    rows = []
    for name, cmd, payload in hook_cases():
        if args.dry_run:
            print(name, " ".join(cmd))
            continue
        times, out, code = [], "", 0
        for _ in range(args.runs):
            started = time.monotonic()
            done = subprocess.run(cmd, input=json.dumps(payload), capture_output=True, text=True, timeout=60)
            times.append((time.monotonic() - started) * 1000)
            out, code = done.stdout, done.returncode
        rows.append({"hook": name, "median_ms": round(statistics.median(times)),
                     "max_ms": round(max(times)), "exit": code, "chars_added": len(out),
                     "approx_tokens_added": round(len(out) / 4)})
    if not args.dry_run:
        print(json.dumps(rows, indent=2, ensure_ascii=False))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bench", choices=["attribution", "hooks"])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    {"attribution": run_attribution, "hooks": run_hooks}[args.bench](args)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
