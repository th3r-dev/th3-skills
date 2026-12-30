# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Structure selfcheck for the artex skill tree.

    uv run --no-build --locked --script skills/in-progress/artex/scripts/check_artex.py selfcheck [--verbose]

Checks:
  - SKILL.md frontmatter: name, description, and disable-model-invocation: true (user-invoked only)
  - every page in PAGES exists with its minimum tables, its headings and the facts that go stale
  - every local markdown link in every .md resolves
  - no invisible Unicode characters anywhere in the tree
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "artex"
SKILL = "SKILL.md"
PAGES = {
    SKILL: (1, ["When it runs", "Safety gate", "Pick the job", "The task prompt formula",
                "Before creating a task", "Check"], []),
    "references/install.md": (1, ["Quick start", "Ports", "Environment variables", "Health, logs, backup",
                                  "Troubleshooting"],
                              ["docker-compose.desktop.yml", "build-only", "`off`", "ARTEX_UNTRUSTED_BOUNDARY"]),
    "references/prompting.md": (2, ["Goal = proof condition", "Task field cheat sheet",
                                    "Per-class goal templates", "Finding wording", "Stop conditions"],
                                ["prove_goal", "goal_met"]),
    "references/guardrails.md": (2, ["Intercept rules", "Asset interception", "Target gate", "Turbo",
                                     "Budgets", "Approvals audit"],
                                 ["turbo: false", "decided_by", "argv", "target_gate",
                                  "match_target", "match_type"]),
    "references/ui-map.md": (2, ["Sidebar", "Task detail tabs", "Which page answers what"], []),
    "references/api.md": (1, ["Auth", "Create a task", "Findings", "Health, traffic, logs"],
                          ["/api/auth/login", "/api/tasks", "/api/intercept/history", "Bearer"]),
    "references/findings.md": (2, ["Severity", "Triage status", "Report state", "Verification and POE",
                                   "Evidence quotes", "Retests"],
                               ["poe_level", "evidence_quotes", "verification_status", "reproduced"]),
    "references/red-team.md": (2, ["Rules of engagement", "Kill chain and ATT&CK", "Wording templates",
                                   "Mapped to ARTEX fields"], ["ATT&CK", "CVSS"]),
    "references/blue-team.md": (1, ["Detection engineering", "IOC, IOA and TTP", "Triage",
                                    "Incident response lifecycle", "ARTEX controls and detections"],
                                ["Sigma", "YARA", "NIST SP 800-61"]),
    "references/bench.md": (2, ["Local labs", "Remote target gate", "Run the bench",
                                "Task settings for a bench", "Reading the result"],
                            ["scope-file", "authorization", "owner"]),
}
FIXED_FIELDS = {"name": NAME, "disable-model-invocation": "true"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
INVISIBLE = re.compile(r"[\u00AD\u200B-\u200D\u2060\u202A-\u202E\u2066-\u2069\uFEFF]")
TEXT_EXTS = {".md", ".py", ".json", ".yml", ".yaml", ".svg", ".html", ".txt"}


def page_problems(rel: str, text: str):
    tables, headings, facts = PAGES[rel]
    lower = text.lower()
    yield from (f"{rel}: missing '{h}'" for h in headings if h.lower() not in lower)
    yield from (f"{rel}: missing fact {f!r}" for f in facts if f not in text)
    rows = sum(line.startswith("|") and line.endswith("|") and line.count("|") >= 3
               for line in map(str.strip, text.splitlines()))
    if rows < tables * 3:
        yield f"{rel}: expected at least {tables} table(s), found ~{rows // 3}"


def frontmatter_problems(text: str):
    head = re.match(r"---\n(.*?)\n---", text, re.DOTALL)
    pairs = re.findall(r"^([\w-]+):(.*)$", head.group(1), re.MULTILINE) if head else []
    fields = {key: value.strip() for key, value in pairs}
    for key, wanted in FIXED_FIELDS.items():
        if fields.get(key) != wanted:
            yield f"{SKILL}: {key} should be {wanted}, is {fields.get(key)!r}"
    if not fields.get("description"):
        yield f"{SKILL}: missing description"


def file_problems(root: Path, path: Path):
    rel = path.relative_to(root)
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".md":
        for link in LINK.findall(text):
            if not link.startswith(("http", "#", "mailto:")) and not (path.parent / link.split("#")[0]).exists():
                yield f"{rel}: broken link -> {link}"
    for number, line in enumerate(text.splitlines(), 1):
        hidden = INVISIBLE.search(line)
        if hidden:
            yield f"{rel}:{number}: invisible character U+{ord(hidden.group()):04X}"


def problems(root: Path):
    for rel in PAGES:
        page = root / rel
        if page.is_file():
            yield from page_problems(rel, page.read_text(encoding="utf-8"))
        else:
            yield f"missing: {rel}"
    if (root / SKILL).is_file():
        yield from frontmatter_problems((root / SKILL).read_text(encoding="utf-8"))
    for path in sorted(root.rglob("*")):
        if path.suffix in TEXT_EXTS and path.is_file():
            yield from file_problems(root, path)


def selfcheck(root: Path = ROOT, verbose: bool = False) -> int:
    found = list(problems(root))
    if verbose:
        for rel in PAGES:
            print(f"  {'BAD' if any(rel in p for p in found) else 'OK '} {rel}")
    if not found:
        print(f"OK: {NAME} skill tree structure is valid")
        return 0
    print("\n".join([f"FAIL: {len(found)} error(s)", *(f"  x {p}" for p in found)]))
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=f"{NAME} skill structure checks")
    parser.add_argument("command", choices=["selfcheck"])
    parser.add_argument("--verbose", "-v", action="store_true")
    return selfcheck(verbose=parser.parse_args().verbose)


if __name__ == "__main__":
    sys.exit(main())
