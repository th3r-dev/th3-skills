#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check a plan's ARCHITECTURE.md before anything is built on it, and that the product is not the PoC copied over.

  check_architecture.py <plan folder> [--root <project root>] [--built]
  check_architecture.py --selftest

templates/ARCHITECTURE.md is the shape. It passes when the user approved it (with the date) or it says it was assumed,
a reader who didn't write it challenged it (or it says why nobody did), every section is filled, each setup row says who
decided, each requirement id in the plan's spec is owned by a part, the quality targets are a table with a number in each
row, the product and PoC folders are apart, and no product source file is mostly PoC lines without being listed as
ported. A ported file brings its tests, unless it is markup or a *.config.* file. --built also needs the product folder
and the tests of ported files to be there.

The copy check leaves out tests, vendor and build folders, dot folders, work/, design/, files under 10 real lines and
framework starter files: *.config.*, *.d.ts, main.jsx/tsx, layout.jsx/tsx, globals.css, index.css, App.css,
reportWebVitals, setupTests, polyfills, and Django's manage.py, settings.py, wsgi.py and asgi.py.

The plan folder, PoC code and Product code are read from the project root. The files in the Code table are read from the
product folder, and their PoC files from the PoC folder.

A product made from a PoC needs the PoC folder for the copy check. Once that check has passed with the folder there,
track.py records it in track.json, and after that a missing folder, or `PoC code: none`, is a caution, not a failure.
Exit 1 lists what is wrong.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath

DOC = "ARCHITECTURE.md"
REQUIREMENT = re.compile(r"\b(?:N?FR|CR|KEEP)-\d+\b")
SPEC_ROW = re.compile(r"^[ \t]*(?:(?:[-*|]|\d+[.)])[ \t]*)?\**((?:N?FR|CR|KEEP)-\d+)\**[ \t]*[:|]", re.M)
SECTIONS = ("Setup", "Context", "Parts", "Data", "Interfaces", "Quality targets", "Deployment", "Decisions", "Code")
SETUP = {"platform": "platform and hosting", "stack": "stack", "data store": "data store", "sign-in": "users and sign-in",
         "language": "UI languages", "repo": "repo and CI", "poc": "the PoC"}
CODE = {".astro", ".c", ".cjs", ".cpp", ".cs", ".css", ".dart", ".go", ".h", ".html", ".java", ".js", ".jsx", ".kt", ".lua",
        ".luau", ".mjs", ".php", ".py", ".rb", ".rs", ".scss", ".sh", ".sql", ".svelte", ".swift", ".ts", ".tsx", ".vue"}
MARKUP = {".css", ".html", ".scss"}
CONFIG = re.compile(r"\.config\.\w+$")
STARTER = re.compile(
    r"\.config\.\w+$|\.d\.ts$|^(?:manage|wsgi|asgi|settings)\.py$|^(?:main|layout)\.[jt]sx$"
    r"|^(?:globals|index|App)\.css$|^(?:reportWebVitals|setupTests|polyfills)\.[jt]s$")
USER_APPROVED = re.compile(r"user\W+\d{4}-\d\d-\d\d\b", re.I)
SKIPPED = {".git", ".next", ".nuxt", ".output", ".svelte-kit", ".turbo", ".venv", ".wrangler", "__pycache__", "build",
           "coverage", "dist", "node_modules", "target", "vendor", "venv"}
RECORDS = {"design", "work"}
TEST_FOLDERS = {"__tests__", "e2e", "fixtures", "spec", "test", "tests"}
TEST_NAME = re.compile(r"\.(?:test|spec)\.\w+$|^test_\w+\.py$|_test\.(?:py|go)$|^conftest\.py$")
REAL_LINE = 8
TINY = 10


def project_root(given: str | None) -> Path:
    if given:
        return Path(given).resolve()
    with contextlib.suppress(OSError, subprocess.CalledProcessError):
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(top.stdout.strip()).resolve()
    return Path.cwd().resolve()


def specified(folder: Path) -> set[str]:
    specs = [folder / "SRS.md", *folder.glob("CHANGE*.md")]
    return {found for path in specs if path.is_file() for found in SPEC_ROW.findall(path.read_text(encoding="utf-8"))}


def blank(value: str) -> bool:
    return not re.sub(r"<[^<>]*>", "", value).strip(" \t-–—:.…*_`|")


def sections(text: str) -> dict[str, str]:
    found = {}
    for chunk in re.split(r"^##[ \t]+", text, flags=re.M)[1:]:
        title, _, body = chunk.partition("\n")
        found[title.strip().lower()] = body
    return found


def rows(body: str) -> list[dict]:
    head, found = None, []
    for line in map(str.strip, body.splitlines()):
        if not line.startswith("|"):
            head = None
            continue
        inner = line[1:-1] if line.endswith("|") and not line.endswith("\\|") else line[1:]
        cells = [c.strip(" *`") for c in re.split(r"(?<!\\)\|", inner)]
        if head is None:
            head = [c.lower() for c in cells]
        elif not all(re.fullmatch(r":?-*:?", c) for c in cells):
            found.append(dict(zip(head, cells)))
    return found


def filled(body: str) -> bool:
    in_table = False
    for line in map(str.strip, body.splitlines()):
        header, in_table = line.startswith("|") and not in_table, line.startswith("|")
        if not header and not line.startswith("```") and not blank(line):
            return True
    return False


def field(text: str, name: str) -> str:
    found = re.search(rf"^[>\s*-]*{name}\**[ \t]*:\**[ \t]*(.*)$", text, re.M | re.I)
    value = found.group(1).strip(" *`") if found else ""
    return value if re.sub(r"<[^<>]*>", "", value).strip() else ""


def says_none(value: str) -> bool:
    return value.lower().split()[0].rstrip(",.;") == "none"


def state(folder: Path) -> dict:
    with contextlib.suppress(OSError, ValueError):
        return json.loads((folder / "track.json").read_text(encoding="utf-8"))
    return {}


def sign_off(text: str, parts: dict) -> list[str]:
    found, approved = [], field(text, "Approved")
    if not (USER_APPROVED.match(approved) or re.match(r"assumed\b", approved, re.I)):
        found.append("Approved: must say user <date> once they answered the main choices, or assumed <why> when nobody could")
    reader = field(text, "Challenged by")
    if re.match(r"(?:fresh|user)\b", reader, re.I):
        if not filled(parts.get("challenge", "")):
            found.append("## Challenge is empty: write what the reader objected to and what changed")
    elif not re.match(r"nobody\W+\w", reader, re.I):
        found.append("Challenged by: must say fresh (a reader who didn't write this), user, or nobody with the reason")
    return found


def setup_rows(body: str) -> list[str]:
    table, found = rows(body), []
    for row in table:
        question = row.get("question", "")
        if blank(row.get("answer", "")):
            found.append(f"setup '{question}' has no answer")
        if not re.match(r"(?:user|assumed)\b", row.get("decided by", ""), re.I):
            found.append(f"setup '{question}' does not say who decided: user or assumed")
    asked = " | ".join(row.get("question", "").lower() for row in table)
    return found + [f"setup has no row for {label}" for key, label in SETUP.items() if key not in asked]


def part_rows(folder: Path, body: str) -> list[str]:
    table = [r for r in rows(body) if not blank(r.get("part", ""))]
    found = [f"part '{r['part']}' needs what it does and its interface" for r in table
             if blank(r.get("does", "")) or blank(r.get("interface", ""))]
    if not table:
        found.append("## Parts names no part")
    wanted = specified(folder)
    if not wanted:
        return [*found, "no requirement ids in SRS.md or CHANGE.md beside it: write the spec first"]
    if lost := wanted - {i for r in table for i in REQUIREMENT.findall(r.get("owns", ""))}:
        found.append(f"no part owns {', '.join(sorted(lost))}")
    return found


def target_gaps(body: str) -> list[str]:
    table = rows(body)
    if not table:
        return ["## Quality targets has no table of targets and numbers"] if filled(body) else []
    return [f"quality target '{r.get('target', '')}' has no number" for r in table if not re.search(r"\d", r.get("number", ""))]


def ported(parts: dict, product: Path, built: bool) -> tuple[set[str], list[str]]:
    names = {r.get("part", "").lower() for r in rows(parts.get("parts", ""))}
    listed, found = set(), []
    for row in rows(parts.get("code", "")):
        file, tests = row.get("product file", ""), row.get("tests", "")
        if blank(file):
            continue
        listed.add(PurePosixPath(file).as_posix())
        if row.get("part", "").lower() not in names:
            found.append(f"ported {file}: '{row.get('part', '')}' is not in ## Parts")
        if blank(row.get("why", "")):
            found.append(f"ported {file} has no reason under Why")
        if blank(tests) or says_none(tests):
            if Path(file).suffix.lower() not in MARKUP and not CONFIG.search(file):
                found.append(f"ported {file} brings no test")
        elif built:
            found += [f"ported {file}: its test {name} is not in the product"
                      for name in (t.strip(" `") for t in re.split(r"[,;]", tests)) if not (product / name).is_file()]
    return listed, found


def code_files(base: Path):
    for here, folders, names in os.walk(base):
        skip = SKIPPED | RECORDS if Path(here) == base else SKIPPED
        folders[:] = sorted(f for f in folders if f not in skip and not f.startswith("."))
        found = (Path(here) / n for n in sorted(names) if Path(n).suffix.lower() in CODE and ".min." not in n)
        yield from (p for p in found if p.is_file())


def real_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return [line for line in map(str.strip, text.splitlines()) if len(line) > REAL_LINE]


def compared(product: Path, listed: set[str]):
    for path in code_files(product):
        inside = path.relative_to(product)
        if inside.as_posix() in listed or TEST_FOLDERS & set(inside.parts[:-1]) or TEST_NAME.search(inside.name) or STARTER.search(inside.name):
            continue
        own = real_lines(path)
        if len(own) >= TINY:
            yield inside.as_posix(), own


def copies(source: Path, product: Path, listed: set[str]) -> list[str]:
    origin: dict[str, str] = {}
    for path in code_files(source):
        for line in real_lines(path):
            origin.setdefault(line, path.relative_to(source).as_posix())
    found = []
    for name, own in compared(product, listed):
        shared = [origin[line] for line in own if line in origin]
        if len(shared) * 2 > len(own):
            found.append(f"{name}: {len(shared) / len(own):.0%} of its lines are the PoC's "
                         f"(most from {Counter(shared).most_common(1)[0][0]}) and it is not listed as ported")
    return found


def copy_checked(folder: Path, root: Path) -> str:
    """The `PoC code` folder when the copy check can run now and finds nothing, else an empty string."""
    page = folder / DOC
    if not page.is_file():
        return ""
    text = page.read_text(encoding="utf-8")
    poc, product = field(text, "PoC code"), field(text, "Product code")
    if not poc or not product or says_none(poc) or says_none(product):
        return ""
    source, made = (root / poc).resolve(), (root / product).resolve()
    if not source.is_dir() or not made.is_dir() or made.is_relative_to(source) or source.is_relative_to(made):
        return ""
    listed = ported(sections(text), made, False)[0]
    present = any((made / name).is_file() for name in listed) or any(compared(made, listed))
    if not present or copies(source, made, listed):
        return ""
    return PurePosixPath(poc).as_posix()


def code_folders(folder: Path, root: Path, text: str, parts: dict, built: bool) -> list[str]:
    poc, product = field(text, "PoC code"), field(text, "Product code")
    if not poc or not product or says_none(product):
        return ["## Code needs the lines `PoC code: <folder, or none>` and `Product code: <folder>`"]
    made = (root / product).resolve()
    listed, found = ported(parts, made, built)
    if built and not made.is_dir():
        found.append(f"Product code: {product} is not there")
    checked = state(folder).get("copy_checked", "")
    if says_none(poc):
        origin = state(folder).get("from")
        return [*found, f"PoC code: says none, but this plan was built from {origin}"] if origin and not checked else found
    source = (root / poc).resolve()
    if made.is_relative_to(source) or source.is_relative_to(made):
        return [*found, f"the product and the PoC must be separate folders, neither inside the other: {product}, {poc}"]
    if not source.is_dir():
        if checked == PurePosixPath(poc).as_posix():
            return found
        return [*found, f"PoC code: {poc} is not a folder, and the copy check has to pass once with it there"]
    return [*found, *copies(source, made, listed)]


def problems(folder: Path, root: Path, built: bool = False) -> list[str]:
    page = folder / DOC
    if not page.is_file():
        return [f"no {DOC} in {folder}: copy it there from the plans skill's templates folder and fill it"]
    text = page.read_text(encoding="utf-8")
    parts = sections(text)
    return [
        *(f"## {name} is missing or not filled in" for name in SECTIONS if not filled(parts.get(name.lower(), ""))),
        *sign_off(text, parts),
        *setup_rows(parts.get("setup", "")),
        *part_rows(folder, parts.get("parts", "")),
        *target_gaps(parts.get("quality targets", "")),
        *code_folders(folder, root, text, parts, built),
    ]


def cautions(folder: Path, root: Path, checked: str = "") -> list[str]:
    page = folder / DOC
    if not page.is_file():
        return []
    text = page.read_text(encoding="utf-8")
    approved, found = field(text, "Approved"), []
    if approved and not USER_APPROVED.match(approved):
        found.append("**The user has not approved this architecture.** The agent chose it.")
    if field(text, "Challenged by").lower().startswith("nobody"):
        found.append("**Only its author has checked this architecture.**")
    if assumed := [r.get("question", "") for r in rows(sections(text).get("setup", "")) if r.get("decided by", "").lower().startswith("assumed")]:
        found.append(f"**Setup assumed, not asked:** {', '.join(assumed)}.")
    poc = field(text, "PoC code")
    if checked and poc and (says_none(poc) or not (root / poc).is_dir()):
        found.append("**The PoC folder is not here.** The copy check passed when it was, and has not run since.")
    return found


SAMPLE = """# Architecture: shop

Approved: user 2026-01-01, one server and one database
Challenged by: fresh, a reader who saw this file and the spec

## Setup
| Question | Answer | Decided by |
|---|---|---|
| Platform and hosting | one small server, 5 dollars a month | user |
| Stack | Node, its starter | assumed |
| Data store | SQLite | user |
| Users and sign-in | staff with passwords | user |
| UI languages | English and Thai | assumed |
| Repo and CI | a new repo, lint and tests | assumed |
| The PoC | kept read-only | user |

## Context
Staff take orders in a browser.

## Parts
| Part | Does | Owns | Interface |
|---|---|---|---|
| orders | takes an order | FR-1, FR-2 | POST /orders |

## Data
Orders, written by orders, kept a year.

## Interfaces
Browser to server: JSON, 400 on a bad order.

## Quality targets
| Target | Number | Checked by |
|---|---|---|
| order saved | 1 s | test/order.test.js |

## Deployment
One container. The last image undoes a release.

## Decisions
| Question | Chosen | Instead of | Why |
|---|---|---|---|
| database | SQLite | Postgres | one machine |

## Challenge
| Objection from the reader | What changed, or why not |
|---|---|
| two buyers, one item | a unique key |

## Code

PoC code: {poc}
Product code: {product}

| Product file | PoC file | Part | Tests | Why |
|---|---|---|---|---|
"""


def selftest() -> int:
    templates = Path(__file__).resolve().parent.parent / "templates"
    template = (templates / DOC).read_text(encoding="utf-8")
    assert all(f"\n## {name}\n" in template for name in (*SECTIONS, "Challenge")), "the template lost a section"
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "SRS.md").write_text("1. FR-1: a\nFR-2: b\n2) **NFR-3:** c\n* CR-4: d\n- FR-7 came up in review\n", encoding="utf-8")
        change = (templates / "CHANGE.md").read_text(encoding="utf-8").replace("KEEP-n", "KEEP-9")
        (Path(tmp) / "CHANGE.md").write_text(change, encoding="utf-8")
        assert {"FR-1", "FR-2", "NFR-3", "CR-4", "KEEP-9"} <= specified(Path(tmp)) and "FR-7" not in specified(Path(tmp))
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root, poc = base / "shop", base / "shop-poc"
        plan = root / "work" / "plans" / "shop"
        for folder in (plan, poc / "src", root / "src", root / "test"):
            folder.mkdir(parents=True)
        code = "".join(f"export const item{n} = price * {n};\n" for n in range(TINY))
        (poc / "src" / "cart.js").write_text(code, encoding="utf-8")
        (plan / "SRS.md").write_text("- FR-1: a\n- FR-2: b\n", encoding="utf-8")
        good = SAMPLE.format(poc="../shop-poc", product=".")

        def says(text: str = "", doc: str = good, built: bool = False) -> None:
            (plan / DOC).write_text(doc, encoding="utf-8")
            found = problems(plan, root, built)
            assert text in "\n".join(found) if text else not found, (text, found)

        def changed(old: str, new: str, text: str) -> None:
            assert old in good, old
            says(text, good.replace(old, new))

        assert "no ARCHITECTURE.md" in problems(plan, root)[0]
        says()
        for text in ("## Context is missing", "Approved: must say", "Challenged by: must say", "setup 'Stack' has no answer",
                     "no part owns FR-1, FR-2", "has no number", "needs the lines"):
            says(text, template)
        changed("Approved: user", "Approved: the agent,", "Approved: must say")
        for said in ("user pending", "not yet", "pending", "user, soon"):
            changed("Approved: user 2026-01-01", f"Approved: {said}", "Approved: must say")
            assert any("not approved" in c for c in cautions(plan, root)), said
        changed("Approved: user", "**Approved:** assumed,", "")
        assert any("not approved" in c for c in cautions(plan, root)) and any("Stack, UI languages" in c for c in cautions(plan, root))
        changed("Challenged by: fresh", "Challenged by: self", "Challenged by: must say")
        changed("Challenged by: fresh, a reader who saw this file and the spec", "Challenged by: nobody", "Challenged by: must say")
        changed("Challenged by: fresh, a reader who saw this file and the spec", "Challenged by: nobody, no second agent here", "")
        assert any("Only its author" in c for c in cautions(plan, root))
        changed("| two buyers, one item | a unique key |\n", "", "## Challenge is empty")
        changed("its starter | assumed", "its starter | me", "setup 'Stack' does not say who decided")
        changed("| Repo and CI | a new repo, lint and tests | assumed |\n", "", "setup has no row for repo and CI")
        changed("FR-1, FR-2", "FR-1", "no part owns FR-2")
        changed("| 1 s |", "| fast |", "quality target 'order saved' has no number")
        changed("| Target | Number | Checked by |\n|---|---|---|\n| order saved | 1 s | test/order.test.js |\n",
                "Fast enough for a few users.\n", "## Quality targets has no table")
        changed("## Deployment", "## Shipping", "## Deployment is missing")

        (root / "src" / "cart.js").write_text(code, encoding="utf-8")
        says("src/cart.js: 100% of its lines are the PoC's (most from src/cart.js)")
        says("brings no test", good + "| src/cart.js | src/cart.js | orders | none | same rules |\n")
        says("'basket' is not in ## Parts", good + "| src/cart.js | src/cart.js | basket | test/cart.js | same rules |\n")
        says("has no reason", good + "| src/cart.js | src/cart.js | orders | test/cart.js | |\n")
        listed = good + "| ./src/cart.js | src/cart.js | orders | test/cart.js | same rules |\n"
        says(doc=listed)
        says("its test test/cart.js is not in the product", listed, built=True)
        (root / "test" / "cart.js").write_text(code, encoding="utf-8")
        says(doc=listed, built=True)
        says(doc=listed + "| vite.config.js | vite.config.js | orders | none | the same starter |\n")
        (root / "src" / "cart.js").write_text(code + code.replace("item", "new"), encoding="utf-8")
        says()
        (root / "src" / "cart.js").write_text("".join(code.splitlines(keepends=True)[:TINY - 1]), encoding="utf-8")
        says()
        says("separate folders", SAMPLE.format(poc="../shop-poc", product="../shop-poc/app"))
        says("separate folders", SAMPLE.format(poc=".", product="app"))
        says("is not there", SAMPLE.format(poc="../shop-poc", product="app"), built=True)
        says("is not a folder", SAMPLE.format(poc="../gone", product="."))
        says(doc=SAMPLE.format(poc="none, there was no PoC", product="."))
        for name in (".claude/scripts/tool.py", "src/main.tsx", "app/layout.tsx", "env.d.ts", "manage.py", "vite.config.ts"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(code, encoding="utf-8")
        (root / "src" / "dangling.js").symlink_to(base / "gone.js")
        says()
        (root / "src" / "main.ts").write_text(code, encoding="utf-8")
        says("src/main.ts: 100%")
        (root / "src" / "main.ts").unlink()
        (plan / "track.json").write_text('{"from": "idea"}', encoding="utf-8")
        says("this plan was built from idea", SAMPLE.format(poc="none", product="."))

        (plan / DOC).write_text(good, encoding="utf-8")
        (root / "src" / "cart.js").write_text(code, encoding="utf-8")
        assert copy_checked(plan, root) == "", "a product that is a copy is not checked"
        (root / "src" / "cart.js").unlink()
        assert copy_checked(plan, root) == "", "an empty product has nothing checked"
        (plan / DOC).write_text(good + "| src/cart.js | src/cart.js | orders | test/cart.js | same rules |\n", encoding="utf-8")
        assert copy_checked(plan, root) == "", "a port that is only planned has nothing checked"
        (plan / DOC).write_text(good, encoding="utf-8")
        (root / "src" / "cart.js").write_text(code.replace("item", "new"), encoding="utf-8")
        assert copy_checked(plan, root) == "../shop-poc"
        gone = SAMPLE.format(poc="../gone", product=".")
        says("is not a folder", gone)
        (plan / "track.json").write_text('{"from": "idea", "copy_checked": "../gone"}', encoding="utf-8")
        says(doc=gone)
        assert any("PoC folder is not here" in c for c in cautions(plan, root, "../gone"))
        says(doc=SAMPLE.format(poc="none, deleted", product="."))
        says("is not a folder", SAMPLE.format(poc="../other", product="."))
    print("selftest ok")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", help="the plan folder, such as work/plans/<slug>")
    ap.add_argument("--root", help="project root (default: the git root, else the current folder)")
    ap.add_argument("--built", action="store_true", help="the product is built: its folder and ported tests must be there")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.folder:
        ap.error("give the plan folder")
    root = project_root(args.root)
    folder = (root / args.folder).resolve()
    found = problems(folder, root, args.built)
    print("\n".join(f"- {p}" for p in found) or "architecture PASS")
    print("".join(f"{c}\n" for c in cautions(folder, root, state(folder).get("copy_checked", ""))), end="")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
