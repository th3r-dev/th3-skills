#!/usr/bin/env python3
"""Check the skills/ bucket layout. Run from the repo root: python3 scripts/check_layout.py [--selftest]

- skills/shipped/<name>/SKILL.md is exactly the plugin.json "skills" list, and each is linked in README.md;
- skills/{in-progress,personal,deprecated}/ never appear in plugin.json or README.md;
- no tracked text file still names a flat skills/<name> path;
- every relative markdown link under skills/ resolves;
- no frontmatter value holds an unquoted ': ', which strict YAML readers such as npx skills reject.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

BUCKETS = ("shipped", "in-progress", "personal", "deprecated")
LINK = re.compile(r"\]\(([^)\s]+)\)")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---(?:\n|\Z)", re.S)
UNQUOTED = re.compile(r"^([\w-]+):[ \t]+(?![\"'|>\[{])(.*)$", re.M)
TEXT = {".md", ".py", ".yml", ".yaml", ".json", ".sh", ".toml", ".mjs", ".js", ""}
MANIFEST = ".claude-plugin/plugin.json"
README = "README.md"


def tracked(root):
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout
    return [root / f for f in out.split("\n") if f]


def _manifest_errs(root, shipped):
    manifest = json.loads((root / MANIFEST).read_text())
    listed = sorted(Path(s).name for s in manifest.get("skills", []))
    if listed != shipped:
        yield f"{MANIFEST} skills {listed} != skills/shipped {shipped}"
    for s in manifest.get("skills", []):
        if not s.startswith("./skills/shipped/"):
            yield f"{MANIFEST} lists a non-shipped path: {s}"


def _readme_errs(root, shipped):
    readme = (root / README).read_text()
    for name in shipped:
        if f"skills/shipped/{name}/" not in readme:
            yield f"{README} has no link to skills/shipped/{name}/"
    for b in BUCKETS[1:]:
        if f"skills/{b}/" in readme:
            yield f"{README} links into skills/{b}/"


def _broken_links(f, text):
    body = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)
    for target in LINK.findall(body):
        if re.match(r"[a-z]+:|#|/|<", target):
            continue
        path = unquote(target.split("#")[0].split("?")[0])
        if path and not (f.parent / path).exists():
            yield f"{f.name}: broken link {target}"


def _frontmatter_errs(text):
    found = FRONTMATTER.match(text)
    for key, value in UNQUOTED.findall(found.group(1)) if found else ():
        if re.search(r":(?:\s|$)", value):
            yield f"{key} needs '>-' or quotes, it holds ': '"


def _file_errs(root):
    all_skills = {p.parent.name for b in BUCKETS for p in (root / "skills" / b).glob("*/SKILL.md")}
    flat = re.compile(r"(?<![\w.\-/])skills/(" + "|".join(map(re.escape, sorted(all_skills))) + r")(?=/)") if all_skills else None
    for f in tracked(root):
        if f.suffix not in TEXT or not f.is_file():
            continue
        try:
            text = f.read_text()
        except UnicodeDecodeError:
            continue
        rel = f.relative_to(root)
        if flat:
            for m in flat.finditer(text):
                yield f"{rel}: flat path skills/{m.group(1)}/ (missing bucket)"
        if f.suffix == ".md":
            for err in _frontmatter_errs(text):
                yield f"{rel}: frontmatter {err}"
        if f.suffix == ".md" and rel.parts[0] == "skills" and "template" not in f.name.lower():
            for err in _broken_links(f, text):
                yield f"{rel.parent}/{err}"


def check(root):
    root = Path(root)
    shipped = sorted(p.parent.name for p in (root / "skills/shipped").glob("*/SKILL.md"))
    return [*_manifest_errs(root, shipped), *_readme_errs(root, shipped), *_file_errs(root)]


def selftest():
    with tempfile.TemporaryDirectory() as d:
        r = Path(d)
        for b, n in (("shipped", "alpha"), ("in-progress", "beta")):
            (r / "skills" / b / n).mkdir(parents=True)
            (r / "skills" / b / n / "SKILL.md").write_text(f"# {n}\n[ok](SKILL.md)\n")
        (r / ".claude-plugin").mkdir()
        (r / ".claude-plugin/plugin.json").write_text(json.dumps({"skills": ["./skills/shipped/alpha"]}))
        (r / "README.md").write_text("[alpha](skills/shipped/alpha/SKILL.md)\n")
        subprocess.run(["git", "init", "-q"], cwd=r, check=True)
        subprocess.run(["git", "add", "-A"], cwd=r, check=True)
        assert check(r) == [], check(r)
        (r / "README.md").write_text("[alpha](skills/shipped/alpha/SKILL.md) [beta](skills/in-progress/beta/SKILL.md) skills/alpha/x\n")
        (r / "skills/shipped/alpha/a v1.0.pdf").write_text("")
        (r / "skills/shipped/alpha/SKILL.md").write_text("---\nname: alpha\ndescription: one: two\n---\n[gone](missing.md) `[code](ignored.md)` [pdf](a%20v1.0.pdf)\n")
        (r / ".claude-plugin/plugin.json").write_text(json.dumps({"skills": ["./skills/in-progress/beta"]}))
        errs = "\n".join(check(r))
        for want in ("README.md links into skills/in-progress/", "flat path skills/alpha/", "broken link missing.md",
                     "plugin.json skills", "non-shipped path", "SKILL.md: frontmatter description needs"):
            assert want in errs, (want, errs)
        assert not list(_frontmatter_errs("---\nname: a\ndescription: >-\n  one: two\n---\n"))
        assert not list(_frontmatter_errs('---\ndescription: "one: two"\nurl: https://a.b\n---\n'))
        assert "ignored.md" not in errs and "a%20v1.0.pdf" not in errs
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    errors = check(Path.cwd())
    print("\n".join(errors) or "layout ok")
    sys.exit(1 if errors else 0)
