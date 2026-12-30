#!/usr/bin/env python3
"""First-run onboarding for the th3-skills front door.

Checks the tools every th3 skill leans on, once per project per machine, and records the result
outside the repo (~/.cache/th3-skills/onboarded/) so later calls skip straight to routing.

Run:
  uv run --no-project python scripts/onboard.py             onboard if not yet done, else print the saved state
  uv run --no-project python scripts/onboard.py --force     re-run the checks
  uv run --no-project python scripts/onboard.py --dry-run   run the checks, write nothing
  uv run --no-project python scripts/onboard.py --selftest
Exit 0 when ready, 1 when a required tool is missing.
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REQUIRED = {
    "uv": "every th3 script runs through uv: https://docs.astral.sh/uv/getting-started/installation/",
    "git": "install git, then re-run",
}
RECOMMENDED = {
    "gh": "only for tickets and PRs (plans when you ask for one, agent-kit team): https://cli.github.com, then `gh auth login`",
}


def project_root():
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
        return Path(top).resolve()
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd().resolve()


def marker_for(root, cache=None):
    base = Path(cache) if cache else Path.home() / ".cache" / "th3-skills" / "onboarded"
    return base / (hashlib.sha256(str(root).encode()).hexdigest()[:16] + ".toon")


def plugin_version():
    manifest = Path(__file__).resolve().parents[4] / ".claude-plugin" / "plugin.json"
    try:
        return json.loads(manifest.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "unknown"


def is_git_repo(root):
    return (root / ".git").exists()


def checks(root, which=shutil.which):
    rows = [(name, "required", bool(which(name)), hint) for name, hint in REQUIRED.items()]
    rows += [(name, "recommended", bool(which(name)), hint) for name, hint in RECOMMENDED.items()]
    rows.append(("git repo", "recommended", is_git_repo(root), "work goes on a branch when there is one, qa and devops expect it: `git init` or clone first"))
    return rows


def to_toon(root, rows, version, today):
    lines = [f"project: {root}", f"onboarded: {today}", f"plugin: {version}", f"checks[{len(rows)}]{{name,level,ok}}:"]
    lines += [f"  {name},{level},{str(ok).lower()}" for name, level, ok, _ in rows]
    return "\n".join(lines) + "\n"


def report(rows):
    for name, level, ok, hint in rows:
        mark = "ok"
        if not ok:
            mark = "MISSING" if level == "required" else "missing"
        print(f"{mark:8} {name} ({level})" + ("" if ok else f": {hint}"))


def onboard(root, force=False, dry_run=False, cache=None, which=shutil.which, today=None):
    marker = marker_for(root, cache)
    if marker.exists() and not force:
        print(f"already onboarded ({marker}):")
        print(marker.read_text(encoding="utf-8"), end="")
        return 0
    rows = checks(root, which)
    report(rows)
    ready = all(ok for _, level, ok, _ in rows if level == "required")
    if not ready:
        print("not ready: install the MISSING tools, then re-run")
        return 1
    if dry_run:
        print("dry run: nothing saved")
        return 0
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(to_toon(root, rows, plugin_version(), today or datetime.date.today().isoformat()), encoding="utf-8")
    print(f"onboarded, saved to {marker}")
    return 0


def selftest():
    with tempfile.TemporaryDirectory() as d:
        root, cache = Path(d) / "proj", Path(d) / "cache"
        root.mkdir()
        bin_dir = "/bin/"
        missing_uv = lambda name: None if name == "uv" else bin_dir + name
        assert onboard(root, cache=cache, which=missing_uv) == 1
        assert not marker_for(root, cache).exists()
        everything = lambda name: bin_dir + name
        assert onboard(root, cache=cache, which=everything, dry_run=True) == 0
        assert not marker_for(root, cache).exists()
        no_gh = lambda name: None if name == "gh" else bin_dir + name
        assert onboard(root, cache=cache, which=no_gh, today="2026-12-17") == 0
        saved = marker_for(root, cache).read_text(encoding="utf-8")
        assert "onboarded: 2026-12-17" in saved and "gh,recommended,false" in saved and "git repo,recommended,false" in saved, saved
        assert onboard(root, cache=cache, which=missing_uv) == 0
        assert onboard(root, cache=cache, which=missing_uv, force=True) == 1
        assert marker_for(root, cache) != marker_for(Path(d) / "other", cache)
    print("selftest ok")
    return 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    return onboard(project_root(), force="--force" in argv, dry_run="--dry-run" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
