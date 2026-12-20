#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check the element map (design/elements.toon) and that the code has every id in it.

    uv run --script elements.py <elements.toon> [<source folder or file> ...]
    uv run --script elements.py --selftest

The map is one TOON table; the format and the rules are in references/testable-elements.md:

    attribute: data-testid
    elements[n]{screen,id,role,message,states,does}:

Findings, one per line, exit 1 on any:
  map       a bad or repeated id, a role that isn't an ARIA one, a row without states, a wrong row count
  missing   the map has the id, the sources don't
  unknown   the sources have the id, the map doesn't
Listed, not counted: dynamic, an id the source builds at run time. Test and spec files are skipped.
Paths must sit inside the folder the script runs from.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

from coverage import parse

ID = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)+(\[\])?")
COUNTER = re.compile(r"-\d+(\[\])?$")
ATTRIBUTE = re.compile(r"^attribute:\s*([\w-]+)\s*$", re.M)
ROLES = frozenset("""alert alertdialog application article banner blockquote button caption cell checkbox code columnheader
combobox complementary contentinfo definition dialog document feed figure form generic grid gridcell group heading img link
list listbox listitem log main marquee math menu menubar menuitem menuitemcheckbox menuitemradio meter navigation note option
paragraph progressbar radio radiogroup region row rowgroup rowheader scrollbar search searchbox separator slider spinbutton
status switch tab table tablist tabpanel term textbox timer toolbar tooltip tree treegrid treeitem""".split())
SOURCES = frozenset((".html", ".htm", ".js", ".jsx", ".mjs", ".ts", ".tsx", ".vue", ".svelte", ".astro", ".php", ".erb", ".j2", ".py"))
SKIP_DIRS = frozenset(("node_modules", "dist", "build", "coverage", "tests", "test", "__tests__", "e2e"))
TEST_FILE = re.compile(r"(?:^test_)|(?:[._-](?:test|spec)\.)")


def check_map(text):
    """(ids, attribute, findings) of the map."""
    tables, findings = parse(text)
    rows, ids = tables.get("elements", []), []
    if not rows:
        findings.append("no elements")
    for row in rows:
        name = row.get("id", "")
        if not ID.fullmatch(name):
            findings.append(f"{name or '(empty)'}: an id is <screen>-<thing>, lower case with hyphens")
        elif not name.startswith(row.get("screen", "") + "-"):
            findings.append(f"{name}: does not start with its screen, {row.get('screen')!r}")
        if COUNTER.search(name):
            findings.append(f"{name}: ends in a counter; mark a repeated element with []")
        if name.removesuffix("[]") in ids:
            findings.append(f"{name}: listed twice")
        if row.get("role") not in ROLES:
            findings.append(f"{name}: {row.get('role')!r} is not an ARIA role")
        if not row.get("states"):
            findings.append(f"{name}: no states")
        ids.append(name.removesuffix("[]"))
    found = ATTRIBUTE.search(text)
    return ids, found[1] if found else "data-testid", findings


def source_files(paths):
    for path in paths:
        if path.is_file():
            yield path
            continue
        for folder, dirs, names in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            yield from (Path(folder) / n for n in sorted(names) if Path(n).suffix in SOURCES and not TEST_FILE.search(n))


def ids_in(text, attribute):
    """(plain ids, dynamic expressions) the attribute has in a source text."""
    plain, dynamic = [], []
    use = re.compile(rf"""(?<![\w.:-])(?P<bound>:|v-bind:)?{re.escape(attribute)}\s*=\s*(?:(?P<q>["'])(?P<v>.*?)(?P=q)|\{{\s*(?P<e>[^}}]*\}}?))""")
    for m in use.finditer(text):
        value = m["v"] if m["v"] is not None else m["e"].rstrip("} ")
        literal = re.fullmatch(r"""["'`]([^"'`$]*)["'`]""", value.strip())
        if m["v"] is not None and not m["bound"] and not re.search(r"[{$<]", value):
            plain.append(value)
        elif literal:
            plain.append(literal[1])
        else:
            dynamic.append(value.strip())
    return plain, dynamic


def compare(ids, attribute, files):
    where, dynamic = {}, []
    for path in files:
        plain, built = ids_in(path.read_text(encoding="utf-8", errors="replace"), attribute)
        for name in plain:
            where.setdefault(name, path)
        dynamic += [f"{path}: {value}" for value in built]
    missing = [name for name in ids if name not in where]
    unknown = [f"{name} ({path})" for name, path in sorted(where.items()) if name not in ids]
    return missing, unknown, dynamic


def inside_cwd(path):
    base, full = Path.cwd().resolve(), Path(path).resolve()
    if full != base and base not in full.parents:
        raise ValueError(f"{path}: outside the current folder ({base})")
    if not full.exists():
        raise ValueError(f"{path}: not found")
    return full


def run(map_path, sources):
    ids, attribute, bad = check_map(map_path.read_text(encoding="utf-8"))
    missing, unknown, dynamic = compare(ids, attribute, source_files(sources)) if sources else ([], [], [])
    for kind, items in (("map", bad), ("missing", missing), ("unknown", unknown), ("dynamic", dynamic)):
        for item in items:
            print(f"{kind:<8} {item}")
    count = len(bad) + len(missing) + len(unknown)
    scope = "map and code" if sources else "map only"
    print(f"{len(ids)} elements, {attribute}, {scope}: {'ok' if not count else f'{count} findings'}")
    return 1 if count else 0


def selftest():
    good = ("attribute: data-testid\nelements[3]{screen,id,role,message,states,does}:\n"
            "  login,login-submit,button,login.submit,default|busy,opens the board\n"
            "  board,board-task[],listitem,,default|done,\n  board,board-empty,status,board.empty,shown,\n")
    ids, attribute, findings = check_map(good)
    assert (ids, attribute, findings) == (["login-submit", "board-task", "board-empty"], "data-testid", [])
    bad = check_map("elements[5]{screen,id,role,message,states,does}:\n  login,Submit,button,,x,\n  login,board-add,button,,x,\n"
                    "  board,board-row-1,row,,x,\n  board,board-add,btn,,,\n")[2]
    for part in ("declares 5", "Submit:", "does not start", "counter", "twice", "ARIA", "no states"):
        assert any(part in f for f in bad), (part, bad)
    html = """<button data-testid="login-submit"></button><li data-testid={`board-${id}`}></li><p data-testid={"board-empty"}>
              <li :data-testid="rowId"></li><b :data-testid="'board-task'"></b><i data-testid='{{ x }}'></i><u my-data-testid="no-match"></u>"""
    plain, dynamic = ids_in(html, "data-testid")
    assert plain == ["login-submit", "board-empty", "board-task"] and len(dynamic) == 3, (plain, dynamic)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        (src / "tests").mkdir(parents=True)
        (src / "a.html").write_text('<p data-testid="login-submit"><p data-testid="login-extra">', encoding="utf-8")
        (src / "a.spec.ts").write_text('<p data-testid="board-task">', encoding="utf-8")
        (src / "tests" / "b.html").write_text('<p data-testid="board-empty">', encoding="utf-8")
        missing, unknown, _ = compare(ids, attribute, source_files([src]))
        assert missing == ["board-task", "board-empty"] and len(unknown) == 1 and unknown[0].startswith("login-extra"), (missing, unknown)
    doc = Path(__file__).resolve().parents[1] / "references" / "testable-elements.md"
    example = re.search(r"```\n(attribute:.*?)```", doc.read_text(encoding="utf-8"), re.S)[1]
    assert check_map(example)[2] == [], check_map(example)[2]
    try:
        inside_cwd("/etc/hosts")
    except ValueError:
        print("selftest ok")
        return 0
    raise AssertionError("a path outside the current folder must be refused")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("map", nargs="?")
    parser.add_argument("sources", nargs="*")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.map:
        parser.error("give the element map, or --selftest")
    try:
        paths = [inside_cwd(p) for p in (args.map, *args.sources)]
    except ValueError as problem:
        parser.error(str(problem))
    return run(paths[0], paths[1:])


if __name__ == "__main__":
    sys.exit(main())
