# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check a frozen design system (design/system.toon) and that the code keeps to it.

  uv run --script system.py <system.toon> [<source folder or file> ...] [--used <earlier system.toon>]
  uv run --script system.py <system.toon> --pick        draw the subject, the first screen and the main list
  uv run --script system.py <system.toon> --search      only the search, before anything is built
  uv run --script system.py --selftest

Findings, one per line, exit 1 on any:
  no-approval   nobody picked the direction (approved: user <date> <pick>, or approved: assumed)
  no-ref        a token or component cites no known reference, or a reference has no address
  no-motion     no motion row for load, hover, go or reduced (kind: tool needs no load), or one cites no known reference
  no-ban        no category, or no banned row for look, emblem, structure or motion with another answer
  own-pick      under ten subjects of ten kinds, over two from the trade's own work after the first four, or picked:, first: or
                list: isn't one that --pick can draw
  usual-search  no search listed, or a gallery was searched with the category's own words
  usual-refs    more than one reference is a peer (a site of the same category), or under half come from the subject
  used-refs     more than a third of the addresses were already used by the --used system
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
import random
import re
import sys
import tempfile
from pathlib import Path

HEADER = re.compile(r"^(\w+)\[(\d+)\]\{([^}]+)\}:\s*$")
HEX = re.compile(r"""(?<![\w&/-])(?<!href=["'])#([0-9a-fA-F]{3,8})\b(?!-)""")
FUNCTION = re.compile(r"\b(?:rgb|hsl)a?\(\s*\d[^)]*\)")
PLAIN_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})")
APPROVED = re.compile(r"user \d{4}-\d\d-\d\d\W+\w|assumed")
STYLED = frozenset((".css", ".scss", ".html", ".jsx", ".tsx", ".vue", ".svelte", ".astro"))
SKIP = frozenset(("node_modules", "dist", "build", "refs", "tests", "e2e"))
OWNERS = frozenset(("user", "product"))
MOMENTS = ("load", "hover", "go", "reduced")
REPEATED = 1 / 3
LAYERS = ("look", "emblem", "structure", "motion")
PEERS = 1
SUBJECTS, OBVIOUS, WORKSHOP = 10, 4, 2
WORK = frozenset(("tool", "machine", "material", "waste", "paper"))
FORMS = {
    "first": ("the subject fills the screen and the words sit small at one edge", "the main list is the first screen", "two halves that answer each other",
              "one very large word with the subject inside or behind it", "a place seen from above with things to press on it",
              "a strip that runs sideways past the edge", "the subject runs down the whole page and the sections hang on it"),
    "list": ("each item sits at its place on the picture", "one item at a time, filling the width", "items side by side on one scale",
             "pictures of unequal size, the size meaning something", "an index whose hovered or pressed name changes one large picture",
             "sheets that overlap and come forward", "a row that runs sideways"),
}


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


def check_refs(refs, folder):
    for name, row in refs.items():
        if name not in OWNERS and not row["url"].startswith("http"):
            yield "no-ref", f"{name} has no address"
        picture = folder / "refs" / f"{name}.png"
        if row.get("sha256") and picture.is_file() and hashlib.sha256(picture.read_bytes()).hexdigest() != row["sha256"]:
            yield "ref-changed", name


def check_citations(tables, refs):
    for kind in ("tokens", "components"):
        rows = tables.get(kind, [])
        if not rows:
            yield "no-ref", f"no {kind} listed"
        for row in rows:
            if row["ref"] not in refs:
                yield "no-ref", f"{row['name']} cites {row['ref'] or 'nothing'}"


def check_motion(rows, refs, kind):
    when = {row["when"] for row in rows}
    for moment in MOMENTS:
        if moment not in when and not (moment == "load" and kind == "tool"):
            yield "no-motion", f"no row for {moment}"
    for row in rows:
        if row["ref"] not in refs:
            yield "no-motion", f"{row['when']} cites {row['ref'] or 'nothing'}"


def category_words(meta):
    return [word.strip().lower() for word in meta.get("category", "").split(",") if word.strip()]


def check_banned(words, rows):
    if not words:
        yield "no-ban", "write category: the plain words for this kind of product"
    done = {row["layer"] for row in rows if row["usual"] and row["instead"]}
    for layer in LAYERS:
        if layer not in done:
            yield "no-ban", f"no usual {layer} named and replaced"


def check_subjects(rows):
    kinds = {row["kind"] for row in rows}
    if len(kinds) < SUBJECTS:
        yield "own-pick", f"{len(kinds)} kinds of subject listed, needs {SUBJECTS}"
    work = [row["thing"] for row in rows[OBVIOUS:] if row["kind"] in WORK]
    if len(work) > WORKSHOP:
        yield "own-pick", f"{len(work)} of the trade's own work after the first {OBVIOUS}, at most {WORKSHOP}: {', '.join(work)}"


def check_picked(picked, rows):
    if picked not in [row["thing"] for row in rows[OBVIOUS:]]:
        yield "own-pick", f"picked: {picked or 'nothing'} is not a subject after the first {OBVIOUS}"


def check_forms(meta):
    for part, forms in FORMS.items():
        if meta.get(part) not in forms:
            yield "own-pick", f"{part}: {meta.get(part) or 'nothing'} is not a drawn form"


def check_draw(meta, subjects):
    if meta.get("picked") == "user" and meta.get("approved", "").startswith("user"):
        return []
    return [*check_subjects(subjects), *check_picked(meta.get("picked"), subjects), *check_forms(meta)]


def check_searches(words, rows):
    if not rows:
        yield "usual-search", "no searches listed"
    for row in rows:
        if row["where"] == "gallery" and any(word in row["words"].lower() for word in words):
            yield "usual-search", f"a gallery was searched for {row['words']}"


def origins(words, refs):
    found = {}
    for row in refs:
        if row["id"] in OWNERS or row.get("from") in OWNERS:
            continue
        host = row["url"].lower().split("://")[-1].split("/")[0].removeprefix("www.")
        found[host] = "peer" if any(word in host for word in words) else row.get("from", "")
    return found


def check_origins(words, refs):
    found = origins(words, refs)
    peers = sorted(host for host, origin in found.items() if origin == "peer")
    subject = sum(origin == "subject" for origin in found.values())
    if len(peers) > PEERS:
        yield "usual-refs", f"{len(peers)} peers: {', '.join(peers)}"
    if not found or subject * 2 < len(found):
        yield "usual-refs", f"{subject} of {len(found)} sites come from the subject"


def check_search(meta, tables):
    if meta.get("kind") == "tool":
        return []
    words = category_words(meta)
    return [*check_banned(words, tables.get("banned", [])), *check_draw(meta, tables.get("subjects", [])),
            *check_searches(words, tables.get("searches", [])),
            *check_origins(words, tables.get("refs", []))]


def addresses(tables):
    found = set()
    for row in tables.get("refs", []):
        if row["url"]:
            found.add(row["url"].lower().split("://")[-1].removeprefix("www.").rstrip("/"))
    return found


def check_used(tables, earlier):
    mine = addresses(tables)
    again = mine & addresses(earlier)
    if mine and len(again) / len(mine) > REPEATED:
        yield "used-refs", f"{len(again)} of {len(mine)}: {', '.join(sorted(again))}"


def check_pairs(pairs, tokens):
    if not pairs:
        yield "low-contrast", "no pairs listed"
    for row in pairs:
        text, ground = tokens.get(row["text"], ""), tokens.get(row["ground"], "")
        if not (PLAIN_HEX.fullmatch(text) and PLAIN_HEX.fullmatch(ground)):
            yield "low-contrast", f"{row['text']} on {row['ground']}: not two hex tokens"
        elif contrast(text, ground) < float(row["min"]):
            yield "low-contrast", f"{row['text']} on {row['ground']}: {contrast(text, ground):.2f}, needs {row['min']}"


def check_system(meta, tables, folder):
    refs = {row["id"]: row for row in tables.get("refs", [])}
    tokens = {row["name"]: row["value"] for row in tables.get("tokens", [])}
    found = [] if APPROVED.match(meta.get("approved", "")) else [("no-approval", "write who picked the direction, when and which")]
    found += [*check_refs(refs, folder), *check_citations(tables, refs), *check_pairs(tables.get("pairs", []), tokens),
              *check_motion(tables.get("motion", []), refs, meta.get("kind")), *check_search(meta, tables)]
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


def colours_in(line):
    digits = {m[1] for m in HEX.finditer(line) if len(m[1]) in (3, 4, 6, 8)}
    return sorted({f"#{d}" for d in digits} | set(FUNCTION.findall(line)))


def raw_colours(paths, token_file):
    for path in styled_files(paths):
        if path == token_file:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for colour in colours_in(line):
                yield "raw-colour", f"{path.name}:{number} {colour}"


def inside_cwd(path):
    base, full = Path.cwd().resolve(), Path(path).resolve()
    if full != base and base not in full.parents:
        raise ValueError(f"{path}: outside the current folder ({base})")
    if not full.exists():
        raise ValueError(f"{path}: not found")
    return full


def report(found, summary):
    for kind, note in found:
        print(f"{kind:<13}{note}")
    print(f"{summary}: {f'{len(found)} findings' if found else 'ok'}")
    return 1 if found else 0


def run_pick(system):
    rows = parse(system.read_text(encoding="utf-8"))[1].get("subjects", [])
    found = list(check_subjects(rows))
    if found:
        return report(found, "no draw")
    draw = random.SystemRandom().choice
    print(f"picked: {draw(rows[OBVIOUS:])['thing']}")
    for part, forms in FORMS.items():
        print(f"{part}: {draw(forms)}")
    return 0


def run_search(system):
    meta, tables = parse(system.read_text(encoding="utf-8"))
    return report(check_search(meta, tables), f"{len(tables.get('searches', []))} searches, {len(tables.get('refs', []))} references")


def run(system, sources, used=None):
    meta, tables = parse(system.read_text(encoding="utf-8"))
    tokens, found = check_system(meta, tables, system.parent)
    if used:
        found += check_used(tables, parse(used.read_text(encoding="utf-8"))[1])
    if sources:
        css = inside_cwd(meta.get("css", "")) if meta.get("css") else None
        found += check_css(tokens, css.read_text(encoding="utf-8")) if css else [("token-drift", "no css file named")]
        found += raw_colours(sources, css)
    return report(found, f"{len(tokens)} tokens, {len(tables.get('components', []))} components, {meta.get('approved', 'not approved')}")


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
        bad = {**tables, "pairs": [{"text": "on", "ground": "bg", "min": "4.5"}], "refs": [{"id": "R1", "url": "", "sha256": "0"}], "motion": []}
        kinds = [k for k, _ in check_system({"kind": "tool"}, bad, tmp)[1]]
        assert set(kinds) == {"no-approval", "no-ref", "low-contrast", "ref-changed", "no-motion"} and kinds.count("no-ref") == 6, kinds
        assert len(list(check_motion([], {}, "tool"))) == 3 and list(check_motion([{"when": "go", "ref": "X"}], {}, None))[-1][1] == "go cites X"
        assert [k for k, _ in check_used(tables, tables)] == ["used-refs"] and not list(check_used(tables, {}))
        assert [k for k, _ in check_search({}, {})] == ["no-ban"] * 5 + ["own-pick"] * 4 + ["usual-search", "usual-refs"]
        assert check_draw({"picked": "user", "approved": "user 2026-12-20, A"}, []) == [] and len(check_draw({"picked": "user", "approved": "assumed"}, [])) == 4
        shop = {"category": "bike, cycle", "picked": tables["subjects"][4]["thing"], **{part: forms[0] for part, forms in FORMS.items()}}
        assert list(check_subjects([{"kind": k, "thing": k} for k in ("a", "b", "c", "d", "tool", "paper", "waste", "e", "f", "g")]))[0][1].startswith("3 of")
        assert len(list(check_picked(tables["subjects"][3]["thing"], tables["subjects"]))) == 1 and len(list(check_subjects(tables["subjects"][1:]))) == 1
        sites = [{"id": i, "url": u, "from": f} for i, u, f in (("R1", "https://www.bestbikes.com/x", "gallery"), ("R2", "https://a.org", "peer"), ("R3", "https://b.org", "subject"))]
        usual = {"banned": tables["banned"], "subjects": tables["subjects"], "searches": [{"words": "Bike shop", "where": "gallery"}, {"words": "bike frame jig", "where": "web"}], "refs": sites}
        assert [n for _, n in check_search(shop, usual)] == ["a gallery was searched for Bike shop", "2 peers: a.org, bestbikes.com", "1 of 3 sites come from the subject"]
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
    parser.add_argument("--used")
    parser.add_argument("--pick", action="store_true")
    parser.add_argument("--search", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.system:
        parser.error("give the system file, or --selftest")
    try:
        if args.pick:
            return run_pick(inside_cwd(args.system))
        if args.search:
            return run_search(inside_cwd(args.system))
        return run(inside_cwd(args.system), [inside_cwd(s) for s in args.sources], inside_cwd(args.used) if args.used else None)
    except ValueError as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    sys.exit(main())
