# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check a frozen design system (design/system.toon) and that the code keeps to it.

  uv run --script system.py <system.toon> [<source folder or file> ...]
  uv run --script system.py --selftest

Findings, one per line, exit 1 on any:
  no-approval   nobody picked the direction (approved: user <date> <pick>, or approved: assumed)
  no-ref        a token or component cites no known reference, or a reference has no address
  ref-changed   refs/<id>.png beside the file doesn't match its sha256
  low-contrast  a pair is under its minimum
  token-drift   the css file lacks a token or gives it another value
  raw-colour    a hex, rgb() or hsl() colour outside the token file
Paths must sit inside the folder the script runs from. The format is in references/design-system.md.
"""
import argparse
import csv
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path

HEADER = re.compile(r"^(\w+)\[(\d+)\]\{([^}]+)\}:\s*$")
COLOUR = re.compile(r"(?<![\w&/-])(?<!href=[\"'])#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b(?![\w-])|\b(?:rgb|hsl)a?\(\s*\d[^)]*\)")
STYLED = frozenset((".css", ".scss", ".html", ".jsx", ".tsx", ".vue", ".svelte", ".astro"))
SKIP = frozenset(("node_modules", "dist", "build", "refs", "tests", "e2e"))
OWNERS = frozenset(("user", "product"))


def parse(text):
    meta, tables, rows, columns = {}, {}, None, []
    for line in text.splitlines():
        head = HEADER.match(line)
        if head:
            columns, rows = head[3].split(","), tables.setdefault(head[1], [])
        elif rows is not None and line.startswith("  ") and line.strip():
            rows.append(dict(zip(columns, (c.strip() for c in next(csv.reader([line.strip()])))), _cells=len(next(csv.reader([line.strip()])))))
            if rows[-1]["_cells"] != len(columns):
                raise ValueError(f"{line.strip()[:60]}: {rows[-1]['_cells']} cells, expected {len(columns)}")
        elif ":" in line:
            rows = None
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta, tables


def luminance(colour):
    digits = colour.lstrip("#")
    digits = "".join(c * 2 for c in digits) if len(digits) == 3 else digits
    parts = [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in parts)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    light, dark = sorted((luminance(one), luminance(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def check_system(meta, tables, folder):
    found = []
    if not re.match(r"(user \d{4}-\d\d-\d\d\b.*\w|assumed)", meta.get("approved", "")):
        found.append(("no-approval", "write who picked the direction, when and which"))
    refs = {row["id"]: row for row in tables.get("refs", [])}
    for name, row in refs.items():
        if name not in OWNERS and not row["url"].startswith("http"):
            found.append(("no-ref", f"{name} has no address"))
        picture = folder / "refs" / f"{name}.png"
        if row.get("sha256") and picture.is_file() and hashlib.sha256(picture.read_bytes()).hexdigest() != row["sha256"]:
            found.append(("ref-changed", name))
    for kind in ("tokens", "components"):
        if not tables.get(kind):
            found.append(("no-ref", f"no {kind} listed"))
        for row in tables.get(kind, []):
            if row["ref"] not in refs:
                found.append(("no-ref", f"{row['name']} cites {row['ref'] or 'nothing'}"))
    tokens = {row["name"]: row["value"] for row in tables.get("tokens", [])}
    for row in tables.get("pairs", []):
        text, ground = tokens.get(row["text"], ""), tokens.get(row["ground"], "")
        if not (re.fullmatch(r"#(\w{3}|\w{6})", text) and re.fullmatch(r"#(\w{3}|\w{6})", ground)):
            found.append(("low-contrast", f"{row['text']} on {row['ground']}: not two hex tokens"))
        elif contrast(text, ground) < float(row["min"]):
            found.append(("low-contrast", f"{row['text']} on {row['ground']}: {contrast(text, ground):.2f}, needs {row['min']}"))
    if not tables.get("pairs"):
        found.append(("low-contrast", "no pairs listed"))
    return tokens, found


def check_css(tokens, css):
    plain = lambda value: re.sub(r"\s+", "", value).lower()
    for name, value in tokens.items():
        uses = re.findall(rf"--{re.escape(name)}\s*:\s*([^;}}]+)", css)
        if not uses:
            yield "token-drift", f"--{name} is not in the css"
        elif plain(uses[0]) != plain(value):
            yield "token-drift", f"--{name} is {uses[0].strip()}, the system says {value}"


def styled_files(paths):
    for path in paths:
        if path.is_file():
            yield path
            continue
        for folder, dirs, names in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
            yield from (Path(folder) / n for n in sorted(names) if Path(n).suffix in STYLED)


def raw_colours(paths, token_file):
    for path in styled_files(paths):
        if path == token_file:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for colour in sorted(set(COLOUR.findall(line))):
                yield "raw-colour", f"{path.name}:{number} {colour}"


def inside_cwd(path):
    base, full = Path.cwd().resolve(), Path(path).resolve()
    if full != base and base not in full.parents:
        raise ValueError(f"{path}: outside the current folder ({base})")
    if not full.exists():
        raise ValueError(f"{path}: not found")
    return full


def run(system, sources):
    meta, tables = parse(system.read_text(encoding="utf-8"))
    tokens, found = check_system(meta, tables, system.parent)
    if sources:
        css = inside_cwd(meta.get("css", "")) if meta.get("css") else None
        found += check_css(tokens, css.read_text(encoding="utf-8")) if css else [("token-drift", "no css file named")]
        found += raw_colours(sources, css)
    for kind, note in found:
        print(f"{kind:<13}{note}")
    print(f"{len(tokens)} tokens, {len(tables.get('components', []))} components, {meta.get('approved', 'not approved')}: {f'{len(found)} findings' if found else 'ok'}")
    return 1 if found else 0


def selftest():
    doc = (Path(__file__).resolve().parents[1] / "references" / "design-system.md").read_text(encoding="utf-8")
    meta, tables = parse(re.search(r"```\n(approved:.*?)```", doc, re.S)[1])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        tokens, found = check_system(meta, tables, tmp)
        assert found == [] and len(tokens) == 4, found
        assert 20.9 < contrast("#000", "#ffffff") < 21.1
        (tmp / "refs").mkdir()
        (tmp / "refs" / "R1.png").write_bytes(b"x")
        bad = {**tables, "pairs": [{"text": "on", "ground": "bg", "min": "4.5"}], "refs": [{"id": "R1", "url": "", "sha256": "0"}]}
        kinds = [k for k, _ in check_system({}, bad, tmp)[1]]
        assert set(kinds) == {"no-approval", "no-ref", "low-contrast", "ref-changed"} and kinds.count("no-ref") == 6, kinds
        good = "".join(f"--{n}: {v};" for n, v in tokens.items())
        assert list(check_css(tokens, good)) == []
        assert len(list(check_css(tokens, good.replace("--bg: #ffd94d", "--bg: #fff").replace("--on:", "--off:")))) == 2
        (tmp / "tokens.css").write_text(good, encoding="utf-8")
        (tmp / "a.css").write_text("a{color:#f00;background:var(--bg)}\nb{color:rgba(0,0,0,.4)}", encoding="utf-8")
        (tmp / "a.html").write_text('<a href="#add">x</a><a href="/w#face">y</a>&#128512;', encoding="utf-8")
        raw = list(raw_colours([tmp], tmp / "tokens.css"))
        assert [n for _, n in raw] == ["a.css:1 #f00", "a.css:2 rgba(0,0,0,.4)"], raw
    try:
        parse("refs[1]{id,url}:\n  R1")
    except ValueError:
        print("selftest ok")
        return 0
    raise AssertionError("a short row must be refused")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("system", nargs="?")
    parser.add_argument("sources", nargs="*")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.system:
        parser.error("give the system file, or --selftest")
    try:
        return run(inside_cwd(args.system), [inside_cwd(s) for s in args.sources])
    except ValueError as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    sys.exit(main())
