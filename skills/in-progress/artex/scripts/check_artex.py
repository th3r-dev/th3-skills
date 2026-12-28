# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Structure selfcheck for the artex skill tree.

    uv run --no-build --locked --script skills/in-progress/artex/scripts/check_artex.py selfcheck [--verbose]

Checks, each driven by the tables below:
  - SKILL.md frontmatter: name, description, and disable-model-invocation: true (user-invoked only)
  - every local markdown link in every .md resolves
  - each reference has its required sections and minimum tables
  - the facts that are easy to get stale (defaults, endpoint names) are still present
  - no invisible Unicode characters anywhere in the tree
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "artex"
SECTIONS = {
    "SKILL.md": ["When it runs", "Safety gate", "Pick the job", "The task prompt formula",
                 "Before creating a task", "Check"],
    "references/install.md": ["Quick start", "Ports", "Environment variables", "Health, logs, backup",
                              "Troubleshooting"],
    "references/prompting.md": ["Goal = proof condition", "Task field cheat sheet",
                                "Per-class goal templates", "Finding wording", "Stop conditions"],
    "references/guardrails.md": ["Intercept rules", "Asset interception", "Target gate", "Turbo",
                                 "Budgets", "Approvals audit"],
    "references/ui-map.md": ["Sidebar", "Task detail tabs", "Which page answers what"],
    "references/api.md": ["Auth", "Create a task", "Findings", "Health, traffic, logs"],
    "references/findings.md": ["Severity", "Triage status", "Report state", "Verification and POE",
                               "Evidence quotes", "Retests"],
    "references/red-team.md": ["Rules of engagement", "Kill chain and ATT&CK", "Wording templates",
                               "Mapped to ARTEX fields"],
    "references/blue-team.md": ["Detection engineering", "IOC, IOA and TTP", "Triage",
                                "Incident response lifecycle", "ARTEX controls and detections"],
    "references/bench.md": ["Local labs", "Remote target gate", "Run the bench",
                            "Task settings for a bench", "Reading the result"],
}
TABLES = {
    "SKILL.md": 1,
    "references/install.md": 1,
    "references/prompting.md": 2,
    "references/guardrails.md": 2,
    "references/ui-map.md": 2,
    "references/api.md": 1,
    "references/findings.md": 2,
    "references/red-team.md": 2,
    "references/blue-team.md": 1,
    "references/bench.md": 2,
}
FACTS = {
    "references/install.md": ["docker-compose.desktop.yml", "build-only", "`off`",
                              "ARTEX_UNTRUSTED_BOUNDARY"],
    "references/guardrails.md": ["turbo: false", "decided_by", "argv", "target_gate"],
    "references/findings.md": ["poe_level", "evidence_quotes", "verification_status", "reproduced"],
    "references/prompting.md": ["prove_goal", "goal_met"],
    "references/api.md": ["/api/auth/login", "/api/tasks", "/api/intercept/history", "Bearer"],
    "references/bench.md": ["scope-file", "authorization", "owner"],
    "references/red-team.md": ["ATT&CK", "CVSS"],
    "references/blue-team.md": ["Sigma", "YARA", "NIST SP 800-61"],
}
INVISIBLE = {chr(c) for c in (0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD,
                              *range(0x202A, 0x202F), *range(0x2066, 0x206A))}
TEXT_EXTS = {".md", ".py", ".json", ".yml", ".yaml", ".svg", ".html", ".txt"}


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    pairs = (line.split(":", 1) for line in m.group(1).splitlines()
             if ":" in line and not line.startswith(" "))
    return {k: v for k, v in pairs}


def is_table_row(line):
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and s.count("|") >= 3


def check_frontmatter(root):
    fm = {k.strip(): v.strip()
          for k, v in frontmatter((root / "SKILL.md").read_text(encoding="utf-8")).items()}
    errs = []
    if fm.get("name") != NAME:
        errs.append(f"SKILL.md: name should be {NAME}, is {fm.get('name')!r}")
    if not fm.get("description"):
        errs.append("SKILL.md: missing description")
    if fm.get("disable-model-invocation") != "true":
        errs.append("SKILL.md: needs disable-model-invocation: true (runs only when the user calls it)")
    return errs


def check_links(root):
    errs = []
    for md in root.rglob("*.md"):
        for link in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")):
            if link.startswith(("http", "#", "mailto:")):
                continue
            if not (md.parent / link.split("#")[0]).exists():
                errs.append(f"{md.relative_to(root)}: broken link -> {link}")
    return errs


def check_sections(root):
    errs = []
    for rel, needed in SECTIONS.items():
        p = root / rel
        if not p.is_file():
            errs.append(f"missing: {rel}")
            continue
        text = p.read_text(encoding="utf-8").lower()
        errs += [f"{rel}: missing '{s}'" for s in needed if s.lower() not in text]
    for rel, n in TABLES.items():
        p = root / rel
        rows = sum(is_table_row(line) for line in p.read_text(encoding="utf-8").splitlines()) if p.is_file() else 0
        if rows < n * 3:
            errs.append(f"{rel}: expected at least {n} table(s), found ~{rows // 3}")
    return errs


def check_facts(root):
    errs = []
    for rel, facts in FACTS.items():
        p = root / rel
        text = p.read_text(encoding="utf-8") if p.is_file() else ""
        errs += [f"{rel}: missing fact {fact!r}" for fact in facts if fact not in text]
    return errs


def check_invisible(root):
    errs = []
    for p in root.rglob("*"):
        if p.suffix not in TEXT_EXTS or not p.is_file():
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            ch = next((c for c in line if c in INVISIBLE), None)
            if ch:
                errs.append(f"{p.relative_to(root)}:{n}: invisible character U+{ord(ch):04X}")
    return errs


CHECKS = (check_frontmatter, check_links, check_sections, check_facts, check_invisible)


def selfcheck(root=ROOT, verbose=False):
    errors = []
    for check in CHECKS:
        found = check(root)
        if verbose:
            print(f"  {'OK ' if not found else 'BAD'} {check.__name__}")
        errors += found
    if errors:
        print(f"FAIL: {len(errors)} error(s)")
        for e in errors:
            print(f"  x {e}")
        return 1
    print(f"OK: {NAME} skill tree structure is valid")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="artex skill structure checks")
    sub = parser.add_subparsers(dest="cmd")
    sc = sub.add_parser("selfcheck", help="Validate skill tree structure")
    sc.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()
    if args.cmd != "selfcheck":
        parser.print_help()
        sys.exit(1)
    sys.exit(selfcheck(verbose=args.verbose))
