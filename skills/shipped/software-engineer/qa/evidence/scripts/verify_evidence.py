#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check that a run's evidence proves the feature, not just that the tools ran.

    uv run verify_evidence.py <run>                         # results.toon | results.csv | evidence/index.csv
    uv run verify_evidence.py <run> --claims claims.txt     # every claim needs a verified feature case
    uv run verify_evidence.py <run> --todo <run>/readback.csv   # only the screenshots a reader still has to open
    uv run verify_evidence.py --selftest

A row is one step: step, title, kind (feature|setup|teardown|hygiene, default feature), claim, status,
expected, actual, screenshot, data (several paths split by ';'). <run>/seen.csv (step,screenshot,seen)
holds what a reader saw in each screenshot, "yes: ...", "no: ..." or "card: ..." (a page drawn from text or
data, not the app's own screen), written without reading `actual`. A screenshot is a capture of the app:
a card in the screenshot column, or a screenshot path under cards/, fails; a card belongs in `data`.
An optional `sha` column in seen.csv pins a read to the image bytes: a changed image needs a new read.
A before/after pair (compare.csv in the run or in evidence/<item>/: point, before_shot, after_shot, optional
before_note / after_note; shot paths relative to that file) is read as one: <run>/pairs-seen.csv
(before,after,seen,sha) says "same: ..." when both show the same screen, record and section, "differ: ...", or
"unchanged: ..." when the result on both sides is the same (no change shown, so the pair fails).
A pair that differs needs a note naming why (the page did not exist yet, another record); a pair with no
before shot needs before_note. `--pairs-todo` lists the pairs still to read.
Paths must sit inside the folder it runs from. Writes <run>/verify.md (or --out); exits 0 only when the verdict is PASS.
The verdict ends with a hash of each file in the run it was judged from, so the plans skill's track.py can tell a
verdict whose files changed from one that still holds, on any checkout.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

KINDS = ("feature", "setup", "teardown", "hygiene")
RESULTS_TOON, RESULTS_CSV = "results.toon", "results.csv"
TOOL_ONLY = re.compile(
    r"assert|tests?\s*\{\s*\}|tests? (block|pass)|\b[1-5]xx\b|^\s*(http\s*)?[1-5]\d\d\s*$|exit\s*(code\s*)?0\b"
    r"|\bcommitted\b|no errors?\b|ran (ok|successfully)|script (passe[sd]|succeed)",
    re.I,
)
CARD_DIR = "cards"
QUOTED = re.compile(r"'([^']{2,})'|\"([^\"]{2,})\"|“([^”]{2,})”")
CODE_TALK = re.compile(
    r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b|\b[a-z][a-z0-9]*_[a-z0-9_]+\b|\b[a-z]+[A-Z][A-Za-z0-9]*\b"
    r"|\b[\w-]+\.(?:py|tsx?|jsx?|json|csv|toon|sql|ya?ml|png|log)(?::\d+)?\b|\b\w+=\S|(?:^|\s)/[\w-]+/"
    r"|\b(?:env|grep|kubectl|kube|SELECT|WHERE|stack ?trace)\b"
)
SAID_MAX = 200


def parse_toon(text: str) -> list[dict]:
    rows, cur = [], None
    for line in text.splitlines():
        body = line.strip()
        if not body or re.fullmatch(r"\[\d+\]:", body):
            continue
        if body.startswith("- "):
            cur = {}
            rows.append(cur)
            body = body[2:]
        if cur is None or ":" not in body:
            continue
        key, _, val = body.partition(":")
        val = val.strip()
        cur[key.strip()] = json.loads(val) if val.startswith('"') else val
    return rows


def read_export_index(run: Path) -> list[dict]:
    rows = []
    with open(run / "evidence" / "index.csv", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            folder = run / "evidence" / r["folder"]
            shots = []
            if (folder / "steps.csv").exists():
                with open(folder / "steps.csv", encoding="utf-8-sig") as sf:
                    shots = [f"evidence/{r['folder']}/{s['evidence']}" for s in csv.DictReader(sf) if s.get("evidence")]
            rows.append({
                "step": r["no"], "title": r["title"], "kind": "feature", "claim": r.get("claim", ""),
                "status": r["result"], "actual": r.get("actual", ""), "said": r.get("said", ""),
                "expected": r.get("expected") or f"the {r.get('format', '')} file downloads and its parsed rows match the rows on screen",
                "screenshot": ";".join(shots),
            })
    return rows


def load_rows(run: Path) -> list[dict]:
    toon, table = run / RESULTS_TOON, run / RESULTS_CSV
    if toon.exists():
        return parse_toon(toon.read_text(encoding="utf-8"))
    if table.exists():
        with open(table, encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    if (run / "evidence" / "index.csv").exists():
        return read_export_index(run)
    raise SystemExit(f"no {RESULTS_TOON}, {RESULTS_CSV} or evidence/index.csv in {run}")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.is_file() else ""


def load_seen(run: Path) -> dict[tuple[str, str], str]:
    p = run / "seen.csv"
    if not p.exists():
        return {}
    seen = {}
    with open(p, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            shot = r["screenshot"].strip()
            pinned = (r.get("sha") or "").strip()
            if pinned and pinned != sha(run / shot):
                continue
            seen[(str(r["step"]).strip(), shot)] = r["seen"].strip()
    return seen


def todo(run: Path) -> list[dict]:
    rows, seen = load_rows(run), load_seen(run)
    out = []
    for r in rows:
        step = str(r.get("step", "")).strip()
        if (r.get("kind") or "feature").strip().lower() != "feature":
            continue
        for p in paths(r.get("screenshot")):
            if (step, p) not in seen and (run / p).is_file():
                out.append({"step": step, "screenshot": p, "expected": str(r.get("expected") or "").strip(), "sha": sha(run / p)})
    return out


def load_pairs(run: Path) -> list[dict]:
    pairs = []
    for f in [run / "compare.csv", *sorted(run.glob("evidence/*/compare.csv"))]:
        if not f.is_file():
            continue
        base = f.parent.relative_to(run)
        with open(f, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                rel = lambda k: (base / r[k].strip()).as_posix() if (r.get(k) or "").strip() else ""
                pairs.append({"point": (r.get("point") or "").strip(), "step": (r.get("step") or "").strip(),
                              "before": rel("before_shot"), "after": rel("after_shot"),
                              "note": " ".join(filter(None, ((r.get("before_note") or "").strip(), (r.get("after_note") or "").strip())))})
    return pairs


def pair_sha(run: Path, pair: dict) -> str:
    return hashlib.sha256((sha(run / pair["before"]) + sha(run / pair["after"])).encode()).hexdigest()[:12]


def load_pairs_seen(run: Path) -> dict[tuple[str, str], str]:
    p = run / "pairs-seen.csv"
    if not p.exists():
        return {}
    seen = {}
    with open(p, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            key = (r["before"].strip(), r["after"].strip())
            pinned = (r.get("sha") or "").strip()
            if pinned and pinned != pair_sha(run, {"before": key[0], "after": key[1]}):
                continue
            seen[key] = r["seen"].strip()
    return seen


def pairs_todo(run: Path) -> list[dict]:
    seen = load_pairs_seen(run)
    return [{"point": p["point"], "before": p["before"], "after": p["after"], "sha": pair_sha(run, p)}
            for p in load_pairs(run) if p["before"] and p["after"] and (p["before"], p["after"]) not in seen]


def pair_check(run: Path) -> tuple[list[str], list[str]]:
    fails, open_ = [], []
    seen = load_pairs_seen(run)
    for p in load_pairs(run):
        label = f"pair {p['step']} '{p['point']}'"
        if not p["after"]:
            fails.append(f"{label} has no after shot")
            continue
        if not p["before"]:
            if not p["note"]:
                fails.append(f"{label} has no before shot and no before_note saying why")
            continue
        fails += [f"{label}: {f}" for f in link_fails(run, [p["before"], p["after"]])]
        said = seen.get((p["before"], p["after"]))
        if said is None:
            open_.append(f"{label} not read as a pair (pairs-seen.csv)")
        elif said.lower().startswith("unchanged"):
            fails.append(f"{label} shows the same result before and after, so it proves no change: move it to the step table as a regression check and pair the screen the fix changed: {said}")
        elif said.lower().startswith("differ") and not p["note"]:
            fails.append(f"{label} shows two different screens and no note says why: {said}")
        elif not said.lower().startswith(("same", "differ")):
            fails.append(f"{label} pair read is not 'same:' or 'differ:': {said}")
    return fails, open_


def paths(v) -> list[str]:
    return [s.strip() for s in str(v or "").split(";") if s.strip()]


def basic_fails(row: dict, kind: str, actual: str) -> list[str]:
    fails = []
    status = str(row.get("status") or "").strip().upper()
    if kind not in KINDS:
        fails.append(f"kind '{kind}' is not one of {', '.join(KINDS)}")
    if status != "PASS":
        fails.append(f"status is {status or 'empty'}")
    if not actual:
        fails.append("Actual is empty")
    return fails


def link_fails(run: Path, links: list[str]) -> list[str]:
    fails = []
    for p in links:
        full = (run / p).resolve()
        if not full.is_relative_to(run.resolve()):
            fails.append(f"{p} points outside the run")
        elif not full.exists():
            fails.append(f"{p} is linked but missing")
    return fails


def expected_fails(expected: str, actual: str) -> list[str]:
    if not expected:
        return ["Expected is empty"]
    fails = []
    if TOOL_ONLY.search(expected):
        fails.append("Expected states a tool outcome, not what the feature shows (or mark the step setup/teardown/hygiene)")
    for m in QUOTED.finditer(expected):
        text = next(g for g in m.groups() if g)
        if actual and text not in actual:
            fails.append(f"Expected text '{text}' is not in Actual")
    return fails


def code_talk(text: str) -> list[str]:
    return sorted({m.group(0).strip() for m in CODE_TALK.finditer(text)})


def said_fails(said: str) -> list[str]:
    fails = []
    hits = code_talk(said)
    if hits:
        fails.append(f"said reads like a log ({', '.join(hits)}): write what a tester saw, keep the trace in actual")
    if len(said) > SAID_MAX:
        fails.append(f"said is {len(said)} characters: one or two sentences, at most {SAID_MAX}")
    return fails


def needs_said(row: dict) -> bool:
    actual = str(row.get("actual") or "").strip()
    return not str(row.get("said") or "").strip() and (len(actual) > SAID_MAX or bool(code_talk(actual)))


def readback(step: str, shots: list[str], seen: dict) -> tuple[list[str], list[str]]:
    fails, open_ = [], []
    for p in shots:
        said = seen.get((step, p))
        if CARD_DIR in Path(p).parts:
            fails.append(f"{p} is a rendered card in the screenshot column: list it in data, keep the capture as the screenshot")
        elif said is not None and said.lower().startswith("card"):
            fails.append(f"{p} is a rendered card, not a capture of the app: {said}")
        elif said is None:
            open_.append(f"{p} not read back against Expected (seen.csv)")
        elif not said.lower().startswith("yes"):
            fails.append(f"{p} does not show it: {said}")
    return fails, open_


def check(row: dict, run: Path, seen: dict) -> tuple[str, list[str]]:
    step = str(row.get("step", "")).strip()
    kind = (row.get("kind") or "feature").strip().lower()
    expected = str(row.get("expected") or "").strip()
    actual = str(row.get("actual") or "").strip()
    shots, data = paths(row.get("screenshot")), paths(row.get("data"))
    fails = basic_fails(row, kind, actual) + link_fails(run, shots + data) + said_fails(str(row.get("said") or "").strip())
    open_ = []
    if kind == "feature":
        fails += expected_fails(expected, actual)
        if not shots and not data:
            fails.append("no screenshot or data file shows the result")
        shot_fails, open_ = readback(step, shots, seen)
        fails += shot_fails
    if fails:
        return "FAIL", fails + open_
    if open_:
        return "UNVERIFIED", open_
    return "PASS", []


def verify(run: Path, claims: list[str]) -> tuple[str, list[dict], list[str]]:
    rows, seen = load_rows(run), load_seen(run)
    out = []
    for r in rows:
        verdict, why = check(r, run, seen)
        out.append({"step": str(r.get("step", "")), "title": r.get("title", ""),
                    "kind": (r.get("kind") or "feature").lower(), "claim": (r.get("claim") or "").strip(),
                    "verdict": verdict, "why": why, "needs_said": needs_said(r)})
    features = [o for o in out if o["kind"] == "feature"]
    notes = []
    if not features:
        notes.append("no feature case: nothing shows the work itself")
    covered = {o["claim"] for o in features if o["verdict"] == "PASS"}
    for c in claims:
        if c not in covered:
            notes.append(f"claim not proven by a verified feature case: {c}")
    pair_fails, pair_open = pair_check(run)
    notes += pair_fails
    if notes or any(o["verdict"] == "FAIL" for o in out):
        verdict = "FAIL"
        notes += pair_open
    elif pair_open or any(o["verdict"] == "UNVERIFIED" for o in out):
        notes += pair_open
        verdict = "UNVERIFIED"
    else:
        verdict = "PASS"
    return verdict, out, notes


def report(verdict: str, out: list[dict], notes: list[str]) -> str:
    lines = [f"# Evidence check: {verdict}", ""]
    lines += [f"- {n}" for n in notes]
    if notes:
        lines.append("")
    lines += ["| step | kind | verdict | title | why |", "|---|---|---|---|---|"]
    for o in out:
        why = "<br>".join(o["why"]).replace("|", "\\|")
        lines.append(f"| {o['step']} | {o['kind']} | {o['verdict']} | {str(o['title']).replace('|', '/')} | {why} |")
    todo_said = [o["step"] for o in out if o.get("needs_said")]
    if todo_said:
        lines += ["", "## Report wording", "",
                  f"Actual reads like a log and has no `said`, so the report would print the trace: {', '.join(todo_said)}"]
    return "\n".join(lines) + "\n"


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def judged_from(run: Path, claims: Path | None) -> dict[str, str]:
    rows = load_rows(run)
    source = next((run / n for n in (RESULTS_TOON, RESULTS_CSV) if (run / n).exists()), run / "evidence" / "index.csv")
    files = [source, run / "seen.csv", run / "pairs-seen.csv", run / "compare.csv",
             *run.glob("evidence/*/compare.csv"), *run.glob("evidence/*/steps.csv")]
    files += [run / name for r in rows for name in paths(r.get("screenshot")) + paths(r.get("data"))]
    files += [run / pair[side] for pair in load_pairs(run) for side in ("before", "after") if pair[side]]
    base = run.resolve()
    found = {f.resolve() for f in (*files, *([claims] if claims else [])) if f.is_file()}
    return {f.relative_to(base).as_posix(): fingerprint(f) for f in sorted(found) if f.is_relative_to(base)}


def write_verdict(run: Path, claims: Path | None, out: Path) -> tuple[str, str]:
    wanted = [c.strip() for c in claims.read_text(encoding="utf-8").splitlines() if c.strip()] if claims else []
    verdict, rows, notes = verify(run, wanted)
    text = report(verdict, rows, notes)
    read = json.dumps({"files": judged_from(run, claims)}, ensure_ascii=False)
    out.write_text(f"{text}\n<!-- inputs {read} -->\n", encoding="utf-8")
    return verdict, text


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        (run / "01.png").write_bytes(b"png")
        (run / "02.png").write_bytes(b"png")
        (run / CARD_DIR).mkdir()
        (run / CARD_DIR / "06.png").write_bytes(b"png")
        (run / RESULTS_TOON).write_text(
            "[7]:\n"
            "  - step: 1\n    title: create\n    status: PASS\n    expected: \"the request's own assert {} blocks pass\"\n"
            "    actual: HTTP 201\n    data: 01.json\n"
            "  - step: 2\n    title: label\n    claim: A\n    status: PASS\n"
            "    expected: \"the row reads 'Cancelled by API'\"\n    actual: \"row 1: Cancelled by API\"\n    screenshot: 01.png\n"
            "  - step: 3\n    title: list\n    status: PASS\n    expected: \"3 rows on screen\"\n    actual: \"\"\n    screenshot: 02.png\n"
            "  - step: 4\n    kind: setup\n    title: extend key\n    status: PASS\n    expected: APPLY committed\n    actual: committed\n"
            "  - step: 5\n    title: shown\n    status: PASS\n    expected: \"3 rows on screen\"\n    actual: \"3 rows\"\n    screenshot: 02.png\n"
            "  - step: 6\n    title: carded\n    status: PASS\n    expected: \"3 rows on screen\"\n    actual: \"3 rows\"\n    screenshot: cards/06.png\n"
            "  - step: 7\n    title: drawn\n    status: PASS\n    expected: \"3 rows on screen\"\n    actual: \"3 rows\"\n"
            "    screenshot: 01.png\n    data: cards/06.png\n",
            encoding="utf-8",
        )
        verdict, out, notes = verify(run, ["A", "B"])
        by = {o["step"]: o for o in out}
        assert verdict == "FAIL", verdict
        assert by["1"]["verdict"] == "FAIL" and any("tool outcome" in w for w in by["1"]["why"]), by["1"]
        assert any("missing" in w for w in by["1"]["why"]), by["1"]
        assert by["2"]["verdict"] == "UNVERIFIED", by["2"]
        assert by["3"]["verdict"] == "FAIL" and "Actual is empty" in by["3"]["why"], by["3"]
        assert by["4"]["verdict"] == "PASS", by["4"]
        assert any("claim not proven" in n and n.endswith(": B") for n in notes), notes
        (run / "seen.csv").write_text("step,screenshot,seen\n2,01.png,yes: row reads Cancelled by API\n"
                                      "5,02.png,no: loading skeleton\n"
                                      "6,cards/06.png,yes: 3 rows\n7,01.png,card: text lines on a white page\n", encoding="utf-8")
        _, out, _ = verify(run, [])
        by = {o["step"]: o for o in out}
        assert by["2"]["verdict"] == "PASS", by["2"]
        assert [t["step"] for t in todo(run)] == ["3"], todo(run)
        (run / "seen.csv").write_text("step,screenshot,seen,sha\n2,01.png,yes: row reads Cancelled by API," + sha(run / "01.png") + "\n"
                                      "5,02.png,no: loading skeleton,stale0000000\n", encoding="utf-8")
        assert sorted(t["step"] for t in todo(run)) == ["3", "5", "6", "7"], todo(run)
        _, out, _ = verify(run, [])
        by = {o["step"]: o for o in out}
        assert by["2"]["verdict"] == "PASS" and by["5"]["verdict"] == "UNVERIFIED", (by["2"], by["5"])
        (run / "seen.csv").write_text("step,screenshot,seen\n2,01.png,yes: row reads Cancelled by API\n"
                                      "5,02.png,no: loading skeleton\n"
                                      "6,cards/06.png,yes: 3 rows\n7,01.png,card: text lines on a white page\n", encoding="utf-8")
        _, out, _ = verify(run, [])
        by = {o["step"]: o for o in out}
        assert by["5"]["verdict"] == "FAIL" and "loading skeleton" in by["5"]["why"][0], by["5"]
        assert by["6"]["verdict"] == "FAIL" and "screenshot column" in by["6"]["why"][0], by["6"]
        assert by["7"]["verdict"] == "FAIL" and "not a capture" in by["7"]["why"][0], by["7"]
        assert "FAIL" in report(*verify(run, []))
        (run / "claims.txt").write_text("A\r\n", encoding="utf-8", newline="")
        write_verdict(run, run / "claims.txt", run / "verify.md")
        read = json.loads(re.search(r"^<!-- inputs (.*) -->$", (run / "verify.md").read_text(encoding="utf-8"), re.M)[1])["files"]
        assert {"results.toon", "seen.csv", "claims.txt", "01.png", "cards/06.png"} <= set(read) and "verify.md" not in read, read
        assert read["claims.txt"] == hashlib.sha256(b"A\n").hexdigest()[:16], "a checkout may change the line ends"
        log = "pod svc has no env FEATURE_X_ENABLED (env | grep empty); trx_event has no actor 'system'"
        assert needs_said({"actual": log}) and not needs_said({"actual": "3 rows on screen"})
        assert not needs_said({"actual": log, "said": "ยังไม่ได้ Set Config บน Non-Prod"})
        assert said_fails("ยังไม่ได้ Set Config บน Non-Prod รอเปิดแล้วทดสอบซ้ำ") == []
        assert said_fails("ยังไม่ได้ตั้ง FEATURE_X_ENABLED ใน worker.ts:37") and said_fails("ก" * (SAID_MAX + 1))
        assert "Report wording" in report("PASS", [{"step": "9", "kind": "feature", "verdict": "PASS", "title": "t",
                                                    "why": [], "needs_said": True}], [])
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        item = run / "evidence" / "x"
        (item / "shots").mkdir(parents=True)
        for n in ("b1", "a1", "b2", "a2", "b3", "a3", "a4"):
            (item / "shots" / f"{n}.png").write_bytes(n.encode())
        (run / RESULTS_CSV).write_text("step,title,status,expected,actual,data\n1,t,PASS,'x' shows,x shows,evidence/x/shots/a1.png\n", encoding="utf-8")
        (item / "compare.csv").write_text(
            "point,step,before_shot,after_shot,before_note\n"
            "same page,1,shots/b1.png,shots/a1.png,\n"
            "redirect,2,shots/b2.png,shots/a2.png,\n"
            "noted,3,shots/b3.png,shots/a3.png,page not in v1\n"
            "no before,4,,shots/a4.png,\n", encoding="utf-8")
        verdict, _, notes = verify(run, [])
        assert verdict == "FAIL" and any("no before shot and no before_note" in n for n in notes), notes
        assert sorted(t["point"] for t in pairs_todo(run)) == ["noted", "redirect", "same page"], pairs_todo(run)
        rows = [("b1", "a1", "same: list page and the same record"), ("b2", "a2", "differ: Dashboard vs list page"),
                ("b3", "a3", "differ: Dashboard vs list page")]
        (run / "pairs-seen.csv").write_text("before,after,seen,sha\n" + "".join(
            f"evidence/x/shots/{b}.png,evidence/x/shots/{a}.png,{said},"
            f"{pair_sha(run, {'before': f'evidence/x/shots/{b}.png', 'after': f'evidence/x/shots/{a}.png'})}\n"
            for b, a, said in rows), encoding="utf-8")
        assert pairs_todo(run) == [], pairs_todo(run)
        fails, open_ = pair_check(run)
        assert open_ == [] and len(fails) == 2, (fails, open_)
        assert any("'redirect'" in f and "no note" in f for f in fails), fails
        text = (run / "pairs-seen.csv").read_text(encoding="utf-8").replace("differ: Dashboard vs list page,", "unchanged: 0 rows on both sides,", 1)
        (run / "pairs-seen.csv").write_text(text, encoding="utf-8")
        fails, _ = pair_check(run)
        assert any("'redirect'" in f and "proves no change" in f for f in fails), fails
        (item / "shots" / "a1.png").write_bytes(b"changed")
        assert [t["point"] for t in pairs_todo(run)] == ["same page"], pairs_todo(run)
    print("selftest ok")
    return 0


def inside_cwd(path: Path) -> Path:
    """CLI paths come from an agent, so the script reads and writes only inside the folder it runs from."""
    base = Path.cwd().resolve()
    full = (base / path).resolve()
    if not full.is_relative_to(base):
        raise SystemExit(f"{path} is outside the working folder {base}; run the script from a folder that holds it")
    return full


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?", type=Path)
    ap.add_argument("--claims", type=Path, help="one acceptance claim per line; rows name theirs in `claim`")
    ap.add_argument("--out", type=Path, help="where verify.md goes (default <run>/verify.md); point it outside a read-only run")
    ap.add_argument("--todo", type=Path, help="write step,screenshot,expected,sha for each screenshot not yet read back (or changed since) and exit")
    ap.add_argument("--pairs-todo", type=Path, help="write point,before,after,sha for each before/after pair not yet read as one and exit")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.run:
        ap.error("run folder required")
    run = inside_cwd(a.run)
    if a.todo:
        rows = todo(run)
        with open(inside_cwd(a.todo), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["step", "screenshot", "expected", "sha"])
            w.writeheader()
            w.writerows(rows)
        print(f"{len(rows)} screenshot(s) to read back -> {a.todo}")
        return 0
    if a.pairs_todo:
        rows = pairs_todo(run)
        with open(inside_cwd(a.pairs_todo), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["point", "before", "after", "sha"])
            w.writeheader()
            w.writerows(rows)
        print(f"{len(rows)} pair(s) to read back -> {a.pairs_todo}")
        return 0
    verdict, text = write_verdict(run, inside_cwd(a.claims) if a.claims else None, inside_cwd(a.out or run / "verify.md"))
    print(text, end="")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
