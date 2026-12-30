#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""One verdict on a screen's design: the system, the page bench and the critic scores, checked together.

  uv run --script verify_design.py <dir> --system design/system.toon --src <folder or file> [...] [--rework] [--product]
  uv run --script verify_design.py --selftest

<dir> holds what the design steps leave behind:
  glance.toon         from `glance.py --out <dir>`, at a phone, a tablet and a desktop width
  waivers.csv         id,reason: page-bench findings accepted on purpose (optional)
  critics.csv         critic,by,dimension,score: by is fresh (a new session or agent that saw only the pictures),
                      self (whoever built it) or user; the median of each dimension counts
  before/glance.toon  the same bench on the old screens, taken before the first edit (--rework)

--product is for a whole product: decisions.md, flow.md and brand.md must sit beside system.toon, each with real content.
flow.md may sit in <dir> instead, where track.py wants it before the first screen is built.

Dimensions: glance and fit (not generic) need 8, actions, composition, type, spacing and widths need 7, and motion
needs 7 unless the system says kind: tool.

Fails when system.py has a finding, a bench finding has no reason, a width band is missing, a score is missing or
low, the styles changed after the bench, or the scores are older than the bench. Writes <dir>/verify.md and exits 0
only on PASS. Paths must sit inside the folder it runs from.

verify.md ends with a hash of each file it was judged from. A later run goes by those hashes, so a fresh checkout gives
the same verdict; file times decide only what no earlier verdict saw.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import statistics
import sys
import tempfile
from pathlib import Path

import system

BARS = {"glance": 8, "fit": 8, "actions": 7, "composition": 7, "type": 7, "spacing": 7, "widths": 7, "motion": 7}
BANDS = {"phone": (0, 600), "tablet": (600, 1000), "desktop": (1000, 10**6)}
SCORERS = {"fresh": "a fresh critic", "self": "the author", "user": "the user"}
PRODUCT = {"decisions.md": "what was chosen, instead of what, and why", "flow.md": "what people come to do, and each turn", "brand.md": "name, mark, voice and cover"}
SHORTEST = 200
COUNTS = ("words", "fold_words", "explainers", "longest_label")
INPUTS = re.compile(r"^<!-- inputs (\{.*\}) -->$", re.M)


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(handle)]


def read_bench(path: Path) -> tuple[dict, dict]:
    return system.parse(path.read_text(encoding="utf-8")) if path.is_file() else ({}, {})


def check_system(path: Path, sources: list[Path]) -> list[str]:
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        failed = system.run(path, sources)
    return [f"system: {' '.join(line.split())}" for line in said.getvalue().splitlines()[:-1]] if failed else []


def check_bench(folder: Path) -> list[str]:
    budget, tables = read_bench(folder / "glance.toon")
    views = tables.get("views", [])
    if not views:
        return ["no glance.toon: run glance.py --out on this folder"]
    problems = []
    for name, declared in re.findall(r"^(views|findings)\[(\d+)\]", (folder / "glance.toon").read_text(encoding="utf-8"), re.M):
        if (read := len(tables.get(name, []))) != int(declared):
            problems.append(f"glance.toon says {declared} {name} but {read} can be read: run glance.py again")
    for view in sorted({v["view"] for v in views}):
        widths = [int(v["width"]) for v in views if v["view"] == view]
        problems += [f"{view} has no {name} width" for name, (low, high) in BANDS.items() if not any(low <= w < high for w in widths)]
    over = {k for v in views for k in COUNTS if k in budget and int(v[k]) > int(budget[k])}
    waived = {row.get("id", ""): row.get("reason", "") for row in read_csv(folder / "waivers.csv")}
    for name in sorted(over | {f["id"] for f in tables.get("findings", [])}):
        if not waived.get(name):
            problems.append(f"{name}: fix it, or give the reason in waivers.csv")
    return problems


def check_scores(folder: Path, tool: bool) -> tuple[list[str], dict[str, float], set[str]]:
    rows = read_csv(folder / "critics.csv")
    problems, scores = [], {}
    for row in rows:
        try:
            value = float(row.get("score", ""))
        except ValueError:
            value = -1
        if row.get("by") not in SCORERS or row.get("dimension") not in BARS or not 0 <= value <= 10:
            problems.append(f"critics.csv: cannot use {','.join(row.values())}")
            continue
        scores.setdefault(row["dimension"], []).append(value)
    medians = {name: statistics.median(values) for name, values in scores.items()}
    for name, bar in BARS.items():
        if name == "motion" and tool:
            continue
        if name not in medians:
            problems.append(f"no score for {name}")
        elif medians[name] < bar:
            problems.append(f"{name} scored {medians[name]:g}, needs {bar}")
    return problems, medians, {row["by"] for row in rows if row.get("by") in SCORERS}


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def named(path: Path) -> str:
    return Path(os.path.relpath(path)).as_posix()


def design_files(folder: Path) -> dict[str, str]:
    found = [*folder.glob("*.toon"), *folder.glob("*.csv"), folder / "before" / "glance.toon"]
    return {p.relative_to(folder).as_posix(): fingerprint(p) for p in sorted(found) if p.is_file()}


def styles(sources: list[Path]) -> list[Path]:
    return [p for p in system.styled_files(sources) if p.is_file()]


def earlier(folder: Path) -> dict:
    page = folder / "verify.md"
    found = INPUTS.search(page.read_text(encoding="utf-8")) if page.is_file() else None
    with contextlib.suppress(ValueError):
        return json.loads(found[1]) if found else {}
    return {}


def overtaken(source: Path, made: Path, name: str, saw: str | None, had: str | None, before: dict) -> bool:
    newer = source.stat().st_mtime > made.stat().st_mtime
    if not before:
        return newer
    changed = fingerprint(source) != saw
    if fingerprint(made) == had:
        return changed or name in before.get("late", [])
    return changed and newer


def check_age(folder: Path, sources: list[Path], before: dict) -> tuple[list[str], list[str]]:
    bench, scores = folder / "glance.toon", folder / "critics.csv"
    files, seen = before.get("files", {}), before.get("sources", {})
    problems, late = [], []
    if bench.is_file():
        newer = [p for p in styles(sources) if overtaken(p, bench, named(p), seen.get(named(p)), files.get("glance.toon"), before)]
        late = [named(p) for p in newer]
        if newer:
            problems.append(f"changed after the bench, run it again: {', '.join(sorted({p.name for p in newer}))}")
        if scores.is_file() and overtaken(bench, scores, scores.name, files.get("glance.toon"), files.get(scores.name), before):
            late.append(scores.name)
            problems.append("the scores are older than the bench: score the version being handed over, under new critic names")
    return problems, late


def written(path: Path) -> bool:
    return path.is_file() and len(path.read_text(encoding="utf-8").strip()) >= SHORTEST


def check_product(place: Path, folder: Path) -> list[str]:
    return [f"{name} is missing or nearly empty: {holds}" for name, holds in PRODUCT.items()
            if not written(place / name) and not (name == "flow.md" and written(folder / name))]


def compare(folder: Path) -> list[str]:
    lines = ["", "| Screens | Pictures | " + " | ".join(COUNTS) + " | findings |", "|---|---" + "|---" * (len(COUNTS) + 1) + "|"]
    for label, place in (("before", folder / "before"), ("after", folder)):
        views = read_bench(place / "glance.toon")[1].get("views", [])
        if views:
            lines.append(f"| {label} | {len(views)} | " + " | ".join(str(max(int(v[k]) for v in views)) for k in (*COUNTS, "findings")) + " |")
    return [*lines, "", "Each number is the highest of the pictures."]


def verify(folder: Path, path: Path, sources: list[Path], rework: bool, product: bool = False) -> tuple[bool, str]:
    meta = system.parse(path.read_text(encoding="utf-8"))[0]
    problems, medians, scorers = check_scores(folder, meta.get("kind") == "tool")
    aged, late = check_age(folder, sources, earlier(folder))
    problems = [*check_system(path, sources), *check_bench(folder), *problems, *aged]
    if rework and not read_bench(folder / "before" / "glance.toon")[1].get("views"):
        problems.append("no bench of the old screens: before/glance.toon")
    if product:
        problems += check_product(path.parent, folder)
    scored = " and ".join(SCORERS[name] for name in SCORERS if name in scorers) or "nobody"
    lines = [f"# Design check: {'FAIL' if problems else 'PASS'}", "", f"Approved: {meta.get('approved', 'nobody')}", "", f"Scored by: {scored}", "", *(["Checked as: a product", ""] if product else [])]
    lines += [f"- {p}" for p in problems]
    if medians:
        lines += ["", "| Dimension | Score | Needs |", "|---|---|---|", *(f"| {name} | {medians[name]:g} | {bar} |" for name, bar in BARS.items() if name in medians)]
    waivers = read_csv(folder / "waivers.csv")
    if waivers:
        lines += ["", "Accepted on purpose:", "", *(f"- {row.get('id')}: {row.get('reason')}" for row in waivers)]
    read = {"files": design_files(folder), "sources": {named(p): fingerprint(p) for p in styles(sources)}, "late": late}
    return not problems, "\n".join([*lines, *compare(folder), "", f"<!-- inputs {json.dumps(read, ensure_ascii=False)} -->", ""])


def selftest() -> int:
    bench = ("budget:\n  explainers: 0\n  fold_words: 40\n  longest_label: 3\n"
             "views[3]{view,width,words,fold_words,explainers,longest_label,findings,over}:\n"
             "  /a,390,30,20,0,2,1,-\n  /a,820,30,20,0,2,0,-\n  /a,1440,30,20,0,2,0,-\n"
             "findings[1]{view,width,id,where,note}:\n  /a,390,box-crowd,page,5 boxed\n")
    good_system = ("approved: user 2026-12-30, A\ncss: tokens.css\nkind: tool\nrefs[1]{id,url,taken,sha256,from,decides}:\n  R1,https://example.com,2026-12-30,,gallery,all\n"
                   "tokens[2]{name,value,role,ref}:\n  bg,#fff,page,R1\n  ink,#111,text,R1\npairs[1]{text,ground,min}:\n  ink,bg,4.5\n"
                   "components[1]{name,form,states,ref}:\n  button,44 px,rest,R1\n"
                   "motion[3]{when,what,ms,ref}:\n  hover,darker,120,R1\n  go,none,0,R1\n  reduced,none,0,R1\n")
    here = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        os.chdir(root)
        try:
            place, src, toon = root / "out", root / "tokens.css", root / "system.toon"
            (place / "before").mkdir(parents=True)

            def put(**files: str) -> None:
                src.write_text("--bg: #fff; --ink: #111;", encoding="utf-8")
                toon.write_text(files.get("toon", good_system), encoding="utf-8")
                (place / "before" / "glance.toon").write_text(files.get("before", bench), encoding="utf-8")
                (place / "glance.toon").write_text(files.get("bench", bench), encoding="utf-8")
                (place / "waivers.csv").write_text(files.get("waivers", "id,reason\nbox-crowd,a list with row actions\n"), encoding="utf-8")
                scores = files.get("scores", "".join(f"c1,fresh,{d},{b}\n" for d, b in BARS.items() if d != "motion"))
                (place / "critics.csv").write_text("critic,by,dimension,score\n" + scores, encoding="utf-8")
                for age, path in enumerate((place / "critics.csv", place / "glance.toon", src)):
                    os.utime(path, (1000 - age, 1000 - age))

            def says(text: str, ok: bool = False, rework: bool = True, product: bool = False) -> None:
                passed, page = verify(place, toon, [src], rework, product)
                assert passed is ok and text in page, (text, page)

            full = "".join(f"c1,self,{d},9\n" for d in BARS)
            put()
            says("# Design check: PASS", ok=True)
            says("| before | 3 | 30 | 20 | 0 | 2 | 1 |", ok=True)
            says("- flow.md is missing", product=True)
            for name in PRODUCT:
                (root / name).write_text("word " * SHORTEST, encoding="utf-8")
            says("Checked as: a product", ok=True, product=True)
            (root / "flow.md").rename(place / "flow.md")
            says("Checked as: a product", ok=True, product=True)
            (root / "brand.md").write_text("# Brand", encoding="utf-8")
            says("- brand.md is missing or nearly empty", product=True)
            put(waivers="id,reason\nbox-crowd,\n")
            says("- box-crowd: fix it")
            put(bench=bench.replace("/a,390,30,20,0,2", "/a,390,90,70,0,2"))
            says("- fold_words: fix it")
            put(bench=bench.replace("/a,820", "/a,1200"))
            says("- /a has no tablet width")
            put(bench="")
            says("- no glance.toon")
            put(bench=bench.replace("findings[1]", "findings[2]") + "welcome back: now\n  /a,390,second,page,x\n")
            says("- glance.toon says 2 findings but 1 can be read")
            put(before="")
            says("- no bench of the old screens")
            says("# Design check: PASS", ok=True, rework=False)
            put(scores=full.replace("c1,self,type,9", "c1,self,type,6") + "c2,self,type,7\n")
            says("- type scored 6.5, needs 7")
            put(scores=full.replace("c1,self,fit,9\n", ""))
            says("- no score for fit")
            put(scores=full + "c2,friend,fit,9\n")
            says("cannot use c2,friend,fit,9")
            put(scores=full + "c2,fresh,fit,nan\n")
            says("cannot use c2,fresh,fit,nan")
            put(scores=full, toon=good_system.replace("user 2026-12-30, A", "assumed"))
            says("Approved: assumed\n\nScored by: the author", ok=True)
            put(toon=good_system.replace("kind: tool\n", ""))
            says("- no score for motion")
            put(toon=good_system.replace("ink,#111,text,R1", "ink,#111,text,assumed"))
            says("- system: no-ref ink cites assumed")
            put()
            os.utime(src, (2000, 2000))
            says("- changed after the bench, run it again: tokens.css")
            put()
            os.utime(place / "critics.csv", (1, 1))
            says("- the scores are older than the bench")

            def judged() -> None:
                (place / "verify.md").write_text(verify(place, toon, [src], True)[1], encoding="utf-8")

            def checkout(*newest_first: Path) -> None:
                for age, path in enumerate(newest_first):
                    os.utime(path, (3000 - age, 3000 - age))

            put()
            judged()
            checkout(src, place / "glance.toon", place / "critics.csv")
            says("# Design check: PASS", ok=True)
            src.write_text(src.read_text(encoding="utf-8") + "a{}", encoding="utf-8")
            os.utime(src, (1, 1))
            says("- changed after the bench, run it again: tokens.css")
            put()
            judged()
            (place / "glance.toon").write_text("taken: later\n" + bench, encoding="utf-8")
            checkout(place / "critics.csv", place / "glance.toon", src)
            says("- the scores are older than the bench")
            (place / "verify.md").unlink()
            put()
            os.utime(src, (2000, 2000))
            judged()
            checkout(place / "critics.csv", place / "glance.toon", src)
            says("- changed after the bench, run it again: tokens.css")
            judged()
            (place / "glance.toon").write_text("taken: again\n" + bench, encoding="utf-8")
            (place / "critics.csv").write_text((place / "critics.csv").read_text(encoding="utf-8").replace("c1,", "c2,"), encoding="utf-8")
            says("# Design check: PASS", ok=True)
        finally:
            os.chdir(here)
    print("selftest ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--system", default="design/system.toon")
    ap.add_argument("--src", nargs="+")
    ap.add_argument("--rework", action="store_true")
    ap.add_argument("--product", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.folder or not args.src:
        ap.error("give the folder and --src")
    try:
        folder, path, *sources = (system.inside_cwd(p) for p in (args.folder, args.system, *args.src))
        passed, page = verify(folder, path, sources, args.rework, args.product)
    except (OSError, ValueError) as err:
        ap.error(str(err))
    (folder / "verify.md").write_text(page, encoding="utf-8")
    print(INPUTS.sub("", page).rstrip())
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
