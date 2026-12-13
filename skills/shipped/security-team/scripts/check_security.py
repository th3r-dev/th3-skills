# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Structure selfcheck for the security-team skill tree.

    uv run skills/shipped/security-team/scripts/check_security.py selfcheck [--verbose]

Checks, each driven by the tables below:
  - SKILL.md frontmatter: name, description, and disable-model-invocation: true (user-invoked only)
  - every local markdown link in every .md resolves
  - each reference has its required sections and minimum tables
  - every scope file names an owner and an authorization, and prefers non-production
  - no invisible Unicode characters anywhere in the tree
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "security-team"
SECTIONS = {
    "references/artex.md": ["Quick start", "Key environment variables", "Ports", "Approval gates", "Findings", "Scanner toolchain"],
    "references/cloudflare-audit.md": ["The six phases", "How to run it in this skill", "Non-negotiables"],
    "references/agentic-skills-top10.md": ["The ten risks", "Pre-install checklist"] + [f"AST{i:02d}" for i in range(1, 11)],
    "references/skillspector.md": ["What it detects", "Install", "Use", "Limits"],
    "references/subagent-brief.md": ["The eight blocks", "Template", "Model tier", "Parallel agents",
                                     "READ FIRST", "QUESTION TO RESOLVE", "SCOPE", "FORBIDDEN",
                                     "YOUR JOB", "DELIVERABLES", "STYLE RULES", "DONE IS CHECKED BY"],
    "references/evidence-report.md": ["Capture proof before writing prose", "P1", "P2", "P3", "P4", "P5"],
    "references/multi-agent-hunt.md": ["Architecture", "Hunter brief template", "Validator brief template",
                                       "Model tier routing", "How to run it"],
    "references/vuln-classes.md": ["Tool matrix", "Hunt classes", "Fuzzing methodology"],
}
TABLES = {
    "references/practice-targets.md": 4,
    "references/cloudflare-audit.md": 2,
    "references/subagent-brief.md": 3,
    "references/evidence-report.md": 2,
    "references/multi-agent-hunt.md": 2,
    "references/vuln-classes.md": 1,
}
SCOPE_KEYS = ("owner", "authorization", "targets", "prefer_non_production")
INVISIBLE = {chr(c) for c in (0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD, *range(0x202A, 0x202F), *range(0x2066, 0x206A))}
TEXT_EXTS = {".md", ".py", ".json", ".yml", ".yaml", ".svg", ".html", ".txt"}


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    pairs = (line.split(":", 1) for line in m.group(1).splitlines() if ":" in line and not line.startswith(" "))
    return {k: v for k, v in pairs}


def is_table_row(line):
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and s.count("|") >= 3


def check_frontmatter(root):
    fm = {k.strip(): v.strip() for k, v in frontmatter((root / "SKILL.md").read_text(encoding="utf-8")).items()}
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


def check_scopes(root):
    errs = []
    for p in sorted((root / "harness/vdh/scopes").glob("*.json")):
        scope = json.loads(p.read_text(encoding="utf-8"))
        errs += [f"{p.relative_to(root)}: missing '{k}'" for k in SCOPE_KEYS if not scope.get(k)]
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


CHECKS = (check_frontmatter, check_links, check_sections, check_scopes, check_invisible)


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
    parser = argparse.ArgumentParser(description="security-team skill structure checks")
    sub = parser.add_subparsers(dest="cmd")
    sc = sub.add_parser("selfcheck", help="Validate skill tree structure")
    sc.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()
    if args.cmd != "selfcheck":
        parser.print_help()
        sys.exit(1)
    sys.exit(selfcheck(verbose=args.verbose))
