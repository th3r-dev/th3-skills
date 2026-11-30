#!/usr/bin/env python3
"""Prove the agent can do the job before it starts, instead of substituting what it can do.

An agent that cannot load a skill or start a tool does not stop. It reaches for the capability it
has: Python in place of Blender, generated geometry in place of a model, a parse in place of a run.
One project lost ten days that way. So the harness is a gate, not a scaffold - before any task,
the capabilities that task needs are probed, and a missing one stops the work by name.

    harness.py doctor                 # every capability
    harness.py doctor --for model     # only what a modelling task needs
    harness.py doctor --strict        # NOT ASSESSED counts as a failure

Exit 1 when a capability the task needs is missing. stdlib only, no network unless --online.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

PRESENT = "present"
MISSING = "missing"
UNASSESSED = "NOT ASSESSED"

# A capability is only worth probing because something stops without it.
TASKS: dict[str, list[str]] = {
    "luau": ["rokit", "rojo", "lune", "selene", "stylua", "typecheck", "eol"],
    "model": ["blender"],
    "vfx": ["studio-mcp"],
    "playtest": ["studio-mcp"],
    "headless-test": ["open-cloud"],
    "loop": ["skills", "hooks"],
}
BLOCKS = {
    "rokit": "every pinned tool; without it versions drift between CI and the agent",
    "rojo": "building the place from files",
    "lune": "tier 1 tests (rules modules that never touch `game`)",
    "selene": "the lint gate",
    "stylua": "the format gate",
    "typecheck": "the type gate; `--!strict` is a comment until something checks it",
    "eol": "a fresh Windows clone, where stylua --check fails on every file without an LF pin",
    "blender": "every modelling task - do NOT generate geometry instead",
    "studio-mcp": "playtests, VFX authoring and screenshots",
    "open-cloud": "tier 2 tests (a real DataModel, headless)",
    "skills": "the instructions the agent is told to follow",
    "hooks": "the commit gates",
}
KEY_VARS = ("ROBLOX_API_KEY", "RBLX_OC_API_KEY", "OPEN_CLOUD_API_KEY")
TOOL_PINS = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=\s*\"([^\"]+)\"", re.M)
SKILL_REF = re.compile(r"\b([a-z0-9][a-z0-9._-]{2,}):([a-z0-9][a-z0-9._-]{2,})\b")
NOT_PACKAGES = {
    "http", "https", "file", "mailto", "note", "warning", "tip", "status", "agent", "asset",
    "label", "launchmode", "scope", "type", "priority", "universe", "universe-places", "place",
}
BUCKETS = ("shipped", "in-progress", "personal", "deprecated")
MCP_CONFIGS = (
    ".mcp.json",
    ".cursor/mcp.json",
    ".vscode/mcp.json",
    ".codex/config.toml",
)


def inside_work(p: str, what: str = "path") -> str:
    """CLI paths come from an agent, so this script only reads inside the folder it runs from."""
    root = os.path.realpath(os.getcwd())
    full = os.path.realpath(os.path.join(root, os.path.expanduser(p)))
    if full != root and not full.startswith(root + os.sep):
        raise ValueError(
            f"{what} {p!r} is outside the working folder {root}; run the script from that folder"
        )
    return full


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def rokit_pins(root: Path) -> dict[str, str]:
    text = read(root / "rokit.toml")
    if "[tools]" not in text:
        return {}
    tools = text.split("[tools]", 1)[1].split("\n[", 1)[0]
    return {k.lower(): v for k, v in TOOL_PINS.findall(tools)}


def probe_tool(name: str, pins: dict[str, str]) -> tuple[str, str]:
    """A tool counts only when it is pinned *and* runnable; either alone is a drift risk."""
    pinned = pins.get(name)
    on_path = shutil.which(name)
    if pinned and on_path:
        return PRESENT, f"pinned {pinned}"
    if pinned and not on_path:
        return MISSING, f"pinned {pinned} but not on PATH - run `rokit install`"
    if on_path:
        return UNASSESSED, "on PATH but not pinned in rokit.toml - CI and the agent can drift"
    return MISSING, "not pinned and not on PATH"


def probe_rokit(_root: Path, _pins: dict[str, str]) -> tuple[str, str]:
    return (PRESENT, "on PATH") if shutil.which("rokit") else (MISSING, "install Rokit first")


def probe_typecheck(root: Path, pins: dict[str, str]) -> tuple[str, str]:
    runnable = shutil.which("luau-lsp")
    if runnable:
        return PRESENT, "luau-lsp on PATH"
    if "luau-lsp" in pins:
        return MISSING, "pinned but not on PATH - run `rokit install`"
    ci = read(root / "tools" / "ci.py") + read(root / ".github" / "workflows" / "ci.yml")
    if "analyze" in ci:
        return UNASSESSED, "CI mentions analyze but no luau-lsp here - confirm it runs"
    return MISSING, "no type gate; add `luau-lsp analyze src` beside selene and stylua"


def probe_eol(root: Path) -> tuple[str, str]:
    text = read(root / ".gitattributes")
    if not text:
        return MISSING, "no .gitattributes; pin `*.luau text eol=lf`"
    if "eol=lf" in text:
        return PRESENT, "LF pinned"
    return MISSING, "`.gitattributes` has no eol=lf"


def probe_blender(_root: Path) -> tuple[str, str]:
    found = shutil.which("blender") or os.environ.get("BLENDER")
    if found:
        return PRESENT, str(found)
    return MISSING, "no blender on PATH and $BLENDER unset - stop; do not generate geometry"


def probe_studio_mcp(root: Path) -> tuple[str, str]:
    """Configuration is provable from here. A running Studio is not."""
    for name in MCP_CONFIGS:
        text = read(root / name).lower()
        if "studio" in text and "roblox" in text:
            return UNASSESSED, f"configured in {name}; whether Studio is open is unprovable here"
    return MISSING, "no Roblox Studio MCP entry; enable it in Studio, then wire the client"


def probe_open_cloud(root: Path) -> tuple[str, str]:
    key = next((v for v in KEY_VARS if os.environ.get(v)), None)
    ids = read(root / ".env") + read(root / "harness.json")
    has_ids = "universe" in ids.lower()
    if key and has_ids:
        return UNASSESSED, f"${key} set; run with --online to prove a round trip"
    if key:
        return MISSING, f"${key} set but no universe/place id found"
    return MISSING, (
        f"set one of {', '.join(KEY_VARS)} with the "
        "universe.place.luau-execution-session:write scope"
    )


def instruction_files(root: Path) -> list[Path]:
    out = [p for p in (root / "CLAUDE.md", root / "AGENTS.md") if p.is_file()]
    agents = root / ".claude"
    if agents.is_dir():
        out += sorted(p for p in agents.rglob("*.md") if p.is_file())
    return out


def skill_source(root: Path, skill: str) -> str | None:
    """Where a referenced skill could come from, most provable first."""
    if (root / ".claude" / "skills" / skill / "SKILL.md").is_file():
        return "vendored"
    for bucket in BUCKETS:
        if (root / "skills" / bucket / skill / "SKILL.md").is_file():
            return "in this repo"
    manifest = root / ".claude-plugin" / "plugin.json"
    if manifest.is_file() and skill in read(manifest):
        return "declared by the local plugin"
    return None


def referenced_skills(root: Path) -> list[str]:
    found: list[str] = []
    for f in instruction_files(root):
        for line in read(f).splitlines():
            lowered = line.lower()
            for pkg, skill in SKILL_REF.findall(line):
                if pkg in NOT_PACKAGES:
                    continue
                if not pkg.endswith("skills") and "skill" not in lowered:
                    continue
                if skill not in found:
                    found.append(skill)
    return found


def probe_skills(root: Path) -> tuple[str, str]:
    """A skill from an installed external plugin cannot be proven loaded from a script.

    So absent-from-the-repo is NOT ASSESSED, not a failure - unless nothing anywhere provides it,
    which is the case that cost one project ten days.
    """
    if not instruction_files(root):
        return UNASSESSED, "no CLAUDE.md or AGENTS.md to read"
    refs = referenced_skills(root)
    if not refs:
        return PRESENT, "no skill references to resolve"
    unresolved = [s for s in refs if skill_source(root, s) is None]
    if unresolved:
        names = ", ".join(sorted(unresolved))
        return MISSING, (
            f"referenced, nothing here provides it: {names} - vendor it into .claude/skills/ "
            f"or the agent substitutes silently"
        )
    return PRESENT, f"{len(refs)} reference(s) resolve: {', '.join(sorted(refs))}"


def probe_hooks(root: Path) -> tuple[str, str]:
    if not (root / ".git").exists():
        return UNASSESSED, "not a git work tree"
    if (root / ".git" / "hooks" / "pre-commit").is_file():
        return PRESENT, "pre-commit installed"
    return MISSING, "no pre-commit hook installed"


def probe(name: str, root: Path, pins: dict[str, str]) -> tuple[str, str]:
    simple = {
        "rokit": lambda: probe_rokit(root, pins),
        "typecheck": lambda: probe_typecheck(root, pins),
        "eol": lambda: probe_eol(root),
        "blender": lambda: probe_blender(root),
        "studio-mcp": lambda: probe_studio_mcp(root),
        "open-cloud": lambda: probe_open_cloud(root),
        "skills": lambda: probe_skills(root),
        "hooks": lambda: probe_hooks(root),
    }
    if name in simple:
        return simple[name]()
    return probe_tool(name, pins)


def wanted(tasks: list[str] | None) -> list[str]:
    if not tasks:
        names: list[str] = []
        for group in TASKS.values():
            names += [n for n in group if n not in names]
        return names
    out: list[str] = []
    for task in tasks:
        if task not in TASKS:
            raise ValueError(f"unknown --for {task!r}; pick from {', '.join(sorted(TASKS))}")
        out += [n for n in TASKS[task] if n not in out]
    return out


def doctor(root: Path, tasks: list[str] | None) -> list[dict]:
    pins = rokit_pins(root)
    rows = []
    for name in wanted(tasks):
        state, detail = probe(name, root, pins)
        rows.append({"capability": name, "state": state, "detail": detail,
                     "blocks": BLOCKS.get(name, "")})
    return rows


def report(rows: list[dict], strict: bool) -> int:
    width = max((len(r["capability"]) for r in rows), default=10)
    bad = 0
    for r in rows:
        mark = {PRESENT: "ok  ", MISSING: "MISS", UNASSESSED: "????"}[r["state"]]
        print(f"  {mark} {r['capability']:<{width}}  {r['detail']}")
        if r["state"] == MISSING or (strict and r["state"] == UNASSESSED):
            bad += 1
    print()
    for r in rows:
        if r["state"] == MISSING:
            print(f"  blocked: {r['capability']} -> {r['blocks']}")
    unassessed = [r["capability"] for r in rows if r["state"] == UNASSESSED]
    if unassessed:
        print(f"  {UNASSESSED}: {', '.join(unassessed)} (never counted as a pass)")
    if bad:
        print(f"\nharness: {bad} capability(ies) short. Stop and say which; do not substitute.")
        return 1
    print("\nharness: every capability this task needs is present")
    return 0


def selftest() -> int:
    rows = doctor(Path("/nonexistent-harness-root"), ["model"])
    assert len(rows) == 1
    assert rows[0]["capability"] == "blender"
    assert "generate geometry" in rows[0]["blocks"]
    luau = {r["capability"] for r in doctor(Path("/nonexistent-harness-root"), ["luau"])}
    assert luau == set(TASKS["luau"]), luau
    assert len(wanted(None)) == len({n for g in TASKS.values() for n in g})
    try:
        wanted(["nope"])
    except ValueError as exc:
        assert "unknown --for" in str(exc)
    else:
        raise AssertionError("unknown task should raise")
    assert rokit_pins(Path("/nonexistent-harness-root")) == {}
    assert skill_source(Path("/nonexistent-harness-root"), "nope") is None
    print("harness: selftest ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", nargs="?", default="doctor", choices=["doctor"])
    ap.add_argument("--root", default=".", help="project root; default the current folder")
    ap.add_argument("--for", dest="tasks", action="append",
                    help=f"only what one task needs: {', '.join(sorted(TASKS))}")
    ap.add_argument("--strict", action="store_true", help="NOT ASSESSED counts as a failure")
    ap.add_argument("--json", action="store_true", help="machine-readable rows")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    rows = doctor(Path(inside_work(args.root, "--root")), args.tasks)
    if args.json:
        print(json.dumps(rows, indent=2))
        short = [r for r in rows
                 if r["state"] == MISSING or (args.strict and r["state"] == UNASSESSED)]
        return 1 if short else 0
    return report(rows, args.strict)


if __name__ == "__main__":
    sys.exit(main())
