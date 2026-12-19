# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl", "pillow"]
# ///
"""QA test report: <evidence>/ -> one .xlsx a reader can follow without the source tree.

    uv run make_qa_report.py <evidence dir> --out <report.xlsx> --title "<title>" --env UAT --date "16 ธ.ค. 2569"
        [--tester "<who tested>"] [--only-sheets <group> ...] [--labels labels-th.json] [--draft]

Evidence contract (what collect_export.py writes; a hand-made run follows the same columns):
  evidence/environment.csv    key,value                       -> the environment block on Summary
  evidence/index.csv          one row per case; required: no,title,folder,result
                              optional: sheet (the tab; cases with the same sheet share it), tickets, expected
                              (what must be seen), said (the outcome as a tester writes it), actual (the trace,
                              printed when said is empty), cause, next.
                              Any other column shows on Summary.
  evidence/<folder>/steps.csv step,action,result,evidence; optional kind (feature|setup|teardown|hygiene),
                              expected, said, actual, metric, data. evidence and data are paths relative to <folder>,
                              ';' between several.

Workbook: Summary (title, counts, environment, tester, status meanings, metrics, case table), Open items (every
case not PASS with its failed steps, cause and next step), then one tab per sheet group: per case a header block,
the step table and every step's screenshots captioned by step and status. File names, script paths and
credentials never reach a cell. Every feature step needs evidence; --draft builds anyway and marks the gaps.
Tested by defaults to the team from git config (qa.org or the remote's owner, qa.team, user.name).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from PIL import Image


def inside_work(p, what="path"):
    """CLI paths come from an agent, so this script only reads and writes inside the folder it runs from."""
    root = os.path.realpath(os.getcwd())
    full = os.path.realpath(os.path.join(root, os.path.expanduser(str(p))))
    if full != root and not full.startswith(root + os.sep):
        raise SystemExit(f"{what} {p!r} is outside the working folder {root}; run the script from that folder")
    return full


COLS = (2, 9)
ROW_PX = 20
WIDE, PAIR, QUALITY = 1100, 640, 80
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}
NOT_TESTED = "NOT TESTED"
FILL = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "BLOCKED": "FFEB9C", "PARTIAL": "FCE4D6", NOT_TESTED: "D9D9D9"}
WORST = ["FAIL", "BLOCKED", "PARTIAL", NOT_TESTED, "PASS"]
HEAD = PatternFill("solid", fgColor="305496")
BAND = PatternFill("solid", fgColor="D9E1F2")
WHITE = Font(bold=True, color="FFFFFF")
LINK = Font(color="0563C1", underline="single")
FILE_KEYS = {"file", "files", "evidence", "script", "scripts", "ไฟล์", "หลักฐาน", "สคริปต์"}
FILE_EXT = {"png", "jpg", "jpeg", "gif", "webp", "pdf", "xls", "xlsx", "doc", "docx", "ppt", "pptx", "py", "js", "mjs",
            "ts", "sh", "sql", "toon", "json", "yaml", "yml", "csv", "md", "log", "txt", "html", "har", "zip"}
SEPS = set("·,;|")
SECRET = re.compile(r"bearer\s+[\w.-]{12,}|\b(authorization|password|passwd|cookie|token|secret)\s*[:=].*", re.I)
LABELS = {
    "summary_tab": "Summary",
    "open_tab": "Open items",
    "back": "<- back to Summary",
    "counts": "{n} cases: {parts}",
    "env": "Environment",
    "date": "Test date",
    "tested_by": "Tested by",
    "tester": "Development team {who}",
    "meaning_head": "Status meaning",
    "meaning": {
        "PASS": "every test step passed",
        "PARTIAL": "every step that could run passed; the rest wait for a deploy or data",
        "FAIL": "at least one step showed wrong behaviour, with what was seen",
        "BLOCKED": "could not be tested on this environment",
        NOT_TESTED: "not tested yet",
    },
    "metrics_head": "Metrics",
    "m_cases": "Cases",
    "m_steps": "Test steps passed",
    "m_rate": "Step pass rate",
    "m_shots": "Screenshots",
    "m_covered": "Cases with evidence on every step",
    "table": ["No.", "Case", "Tickets", "Result", "Steps passed", "Summary"],
    "open_table": ["No.", "Case", "Result", "Failed steps", "Cause", "Next"],
    "open_none": "every case passed",
    "result": "Result",
    "steps_passed": "steps passed {p}/{n}",
    "tickets": "Tickets",
    "expected": "What must be seen",
    "actual": "Outcome",
    "steps_head": "Test steps",
    "step_cols": {"step": "Step", "kind": "Type", "action": "Test", "expected": "Expected", "actual": "Actual",
                  "metric": "Measured", "result": "Status", "shots": "Evidence"},
    "kind": {"feature": "test", "setup": "setup", "teardown": "teardown", "hygiene": "check"},
    "shots_count": "{n} image(s)",
    "data_only": "data",
    "no_evidence": "none",
    "shots_head": "Evidence (screens from the real run, in step order)",
    "caption": "Step {step}  {result}  {action}",
    "no_image": "(no screenshot for this step)",
    "font": "",
}


def read(path: Path):
    return list(csv.DictReader(path.open(encoding="utf-8-sig")))


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def pathish(word: str) -> bool:
    w = word.strip("()[]{}`'\",;:·|").lower()
    return w.startswith(("./", "../")) or ("." in w and w.rsplit(".", 1)[1] in FILE_EXT)


def file_line(line: str) -> bool:
    head, sep, _ = line.lstrip(" \t-*").partition(":")
    return bool(sep) and head.strip().lower() in FILE_KEYS


def keep_words(line: str) -> str:
    kept: list[str] = []
    for w in SECRET.sub("[redacted]", line).split():
        if pathish(w) or (w in SEPS and (not kept or kept[-1] in SEPS)):
            continue
        kept.append(w)
    while kept and kept[-1] in SEPS:
        kept.pop()
    return " ".join(kept)


def scrub(text) -> str:
    """drop file lists, file names, script paths and credentials: the reader gets the finding, not the tree"""
    lines = (keep_words(ln) for ln in str(text or "").splitlines() if not file_line(ln))
    return "\n".join(ln for ln in lines if ln)


def git(*args) -> str:
    exe = shutil.which("git")
    if not exe:
        return ""
    try:
        return subprocess.run([exe, *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def remote_owner(url: str) -> str:
    m = re.search(r"[:/]([^/:]+)/[^/]+?(?:\.git)?/?$", url or "")
    return m.group(1) if m else ""


def default_tester(labels) -> str:
    org = git("config", "--get", "qa.org") or remote_owner(git("remote", "get-url", "origin"))
    who = " · ".join(x for x in (org, git("config", "--get", "qa.team"), git("config", "--get", "user.name")) if x)
    return labels["tester"].format(who=who).strip()


def tab_name(case, taken) -> str:
    base = re.sub(r"[\[\]:*?/\\]", "-", case.get("sheet") or f"{case['no']} {case['title']}")[:31].strip() or "Case"
    name, i = base, 2
    while name in taken and taken[name] != (case.get("sheet") or case["no"]):
        name, i = f"{base[:28]} {i}", i + 1
    taken[name] = case.get("sheet") or case["no"]
    return name


def outcome(row) -> str:
    return row.get("said") or row.get("actual") or ""


def is_feature(s) -> bool:
    return (s.get("kind") or "feature") == "feature"


def shots_of(s):
    return [x for x in split(s.get("evidence")) if Path(x).suffix.lower() in IMG_EXT]


def cell(ws, row, col, value, bold=False, fill=None):
    c = ws.cell(row=row, column=col, value=value)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    if bold:
        c.font = Font(bold=True)
    if fill:
        c.fill = PatternFill("solid", fgColor=fill)
    return c


def fit(ws, row, texts):
    lines = max((max(1, -(-len(str(t)) // max(1, int(w * 1.1)))) + str(t).count("\n") for t, w in texts), default=1)
    ws.row_dimensions[row].height = max(20, 18 * lines)


def header_row(ws, row, names, widths=None):
    for i, h in enumerate(names, 2):
        c = ws.cell(row=row, column=i, value=h)
        c.font, c.fill = WHITE, HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
        if widths:
            ws.column_dimensions[get_column_letter(i)].width = widths[i - 2]


def step_problems(c, d: Path):
    out = []
    for s in c["_steps"]:
        files = split(s.get("evidence")) + split(s.get("data"))
        if is_feature(s) and not files:
            out.append(f"case {c['no']} step {s.get('step')}: no evidence")
        out += [f"case {c['no']} step {s.get('step')}: missing {x}" for x in files if not (d / x).is_file()]
    return out


def load_cases(evidence: Path, a):
    cases = read(evidence / "index.csv")
    if a.only_sheets:
        cases = [c for c in cases if (c.get("sheet") or "") in a.only_sheets]
    if not cases:
        raise SystemExit("no cases to write")
    taken: dict = {}
    problems = []
    for c in cases:
        c["_tab"] = tab_name(c, taken)
        d = evidence / c["folder"]
        c["_steps"] = read(d / "steps.csv") if (d / "steps.csv").is_file() else []
        feats = [s for s in c["_steps"] if is_feature(s)]
        c["_p"], c["_n"] = sum(s.get("result") == "PASS" for s in feats), len(feats)
        c["_covered"] = bool(feats) and all(split(s.get("evidence")) or split(s.get("data")) for s in feats)
        if not feats:
            problems.append(f"case {c['no']}: no test step in steps.csv")
        problems += step_problems(c, d)
    if problems and not a.draft:
        raise SystemExit("evidence gaps (fix them, or --draft to build anyway):\n  " + "\n  ".join(problems))
    return cases


def key_values(ws, row, pairs, fill_first=False):
    for k, v in pairs:
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
        cell(ws, row, 2, k, bold=not fill_first, fill=FILL.get(k) if fill_first else None)
        ws.merge_cells(start_row=row, start_column=4, end_row=row, end_column=7)
        cell(ws, row, 4, v)
        row += 1
    return row


def metrics(cases, labels):
    p, s = sum(c["_p"] for c in cases), sum(c["_n"] for c in cases)
    shots = sum(len(shots_of(st)) for c in cases for st in c["_steps"])
    return [(labels["m_cases"], str(len(cases))), (labels["m_steps"], f"{p}/{s}"),
            (labels["m_rate"], f"{(100 * p / s if s else 0):.1f}%"), (labels["m_shots"], str(shots)),
            (labels["m_covered"], f"{sum(c['_covered'] for c in cases)}/{len(cases)}")]


def summary(ws, cases, env, a, labels, anchors):
    ws.title = labels["summary_tab"]
    ws["B2"] = scrub(a.title)
    ws["B2"].font = Font(bold=True, size=16)
    n = {k: sum(c["result"] == k for c in cases) for k in FILL}
    ws["B3"] = labels["counts"].format(n=len(cases), parts="  ".join(f"{k} {v}" for k, v in n.items() if v))
    ws["B3"].font = Font(bold=True, size=12)
    block = {labels["env"]: a.env, labels["date"]: a.date, labels["tested_by"]: a.tester}
    block.update({scrub(e["key"]): scrub(e["value"]) for e in env})
    row = key_values(ws, 5, [(k, v) for k, v in block.items() if k and v]) + 1
    ws.cell(row=row, column=2, value=labels["meaning_head"]).font = Font(bold=True)
    shown = [(k, v) for k, v in labels["meaning"].items() if n.get(k) or k in ("PASS", "FAIL", "BLOCKED")]
    row = key_values(ws, row + 1, shown, fill_first=True) + 1
    ws.cell(row=row, column=2, value=labels["metrics_head"]).font = Font(bold=True)
    row = key_values(ws, row + 1, metrics(cases, labels)) + 1
    known = {"no", "title", "tickets", "result", "said", "actual", "folder", "sheet", "expected", "cause", "next"}
    extra = [k for k in cases[0] if k not in known and not k.startswith("_")]
    header_row(ws, row, labels["table"] + extra, [7, 44, 18, 12, 12, 70] + [16] * len(extra))
    ws.freeze_panes = ws.cell(row=row + 1, column=2)
    for c in cases:
        row += 1
        vals = [c["no"], scrub(c["title"]), c.get("tickets", ""), c["result"], f"{c['_p']}/{c['_n']}", scrub(outcome(c))] + \
            [scrub(c.get(k)) for k in extra]
        for j, v in enumerate(vals, 2):
            cell(ws, row, j, v)
        ws.cell(row=row, column=5).fill = PatternFill("solid", fgColor=FILL.get(c["result"], "FFFFFF"))
        link = ws.cell(row=row, column=3)
        link.hyperlink, link.font = f"#'{c['_tab']}'!B{anchors[c['no']]}", LINK
        fit(ws, row, [(vals[1], 44), (vals[5], 70)])


def open_items(ws, cases, labels, anchors):
    ws["B2"] = labels["open_tab"]
    ws["B2"].font = Font(bold=True, size=14)
    ws["B3"].value, ws["B3"].hyperlink, ws["B3"].font = labels["back"], f"#'{labels['summary_tab']}'!A1", LINK
    header_row(ws, 5, labels["open_table"], [7, 40, 12, 14, 60, 40])
    ws.freeze_panes = "B6"
    bad = sorted((c for c in cases if c["result"] != "PASS"), key=lambda c: WORST.index(c["result"]) if c["result"] in WORST else 9)
    if not bad:
        cell(ws, 6, 2, labels["open_none"])
    for row, c in enumerate(bad, 6):
        failed = ", ".join(str(s.get("step")) for s in c["_steps"] if is_feature(s) and s.get("result") != "PASS") or "-"
        vals = [c["no"], scrub(c["title"]), c["result"], failed, scrub(c.get("cause") or outcome(c)) or "-",
                scrub(c.get("next")) or "-"]
        for j, v in enumerate(vals, 2):
            cell(ws, row, j, v)
        ws.cell(row=row, column=4).fill = PatternFill("solid", fgColor=FILL.get(c["result"], "FFFFFF"))
        link = ws.cell(row=row, column=3)
        link.hyperlink, link.font = f"#'{c['_tab']}'!B{anchors[c['no']]}", LINK
        fit(ws, row, [(vals[1], 40), (vals[4], 60), (vals[5], 40)])


def evidence_word(s, labels):
    n_img = len(shots_of(s))
    if n_img:
        return labels["shots_count"].format(n=n_img)
    return labels["data_only"] if split(s.get("data")) else labels["no_evidence"]


def step_table(ws, c, row, labels) -> int:
    steps = c["_steps"]
    ws.cell(row=row, column=2, value=labels["steps_head"]).font = Font(bold=True, size=13)
    row += 1
    keys = ["step", "kind", "action", "expected", "actual", "metric", "result", "shots"]
    keys = [k for k in keys if k in ("step", "action", "result", "shots") or any(outcome(s) if k == "actual" else s.get(k) for s in steps)]
    header_row(ws, row, [labels["step_cols"][k] for k in keys])
    for s in steps:
        row += 1
        shown = {"kind": labels["kind"].get(s.get("kind") or "feature", s.get("kind")), "shots": evidence_word(s, labels),
                 "actual": scrub(outcome(s))}
        texts = []
        for j, k in enumerate(keys, 2):
            v = shown[k] if k in shown else scrub(s.get(k))
            x = cell(ws, row, j, v)
            if k == "result" and s.get(k) in FILL:
                x.fill = PatternFill("solid", fgColor=FILL[s[k]])
            texts.append((v, ws.column_dimensions[get_column_letter(j)].width or 12))
        fit(ws, row, texts)
    return row + 2


def picture(path: Path, width: int):
    with Image.open(path) as im:
        scale = min(1.0, width / im.width)
        small = im.convert("RGB").resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    buf = BytesIO()
    small.save(buf, "JPEG", quality=QUALITY, optimize=True)
    img = XLImage(buf)
    img.width, img.height = small.size
    return img


def rows_of(items):
    groups, pending = [], []
    for s, p in items:
        with Image.open(p) as im:
            wide = im.width / max(1, im.height) > 1.2
        if wide:
            groups.append([(s, p)])
            continue
        pending.append((s, p))
        if len(pending) == 2:
            groups.append(pending)
            pending = []
    return groups + ([pending] if pending else [])


def caption(s, labels):
    return labels["caption"].format(step=s.get("step"), result=s.get("result", ""), action=scrub(s.get("action")))


def shot_grid(ws, c, d: Path, row, labels) -> int:
    items = [(s, d / x) for s in c["_steps"] for x in shots_of(s) if (d / x).is_file()]
    missing = [s for s in c["_steps"] if is_feature(s) and not shots_of(s)]
    if not items and not missing:
        return row
    ws.cell(row=row, column=2, value=labels["shots_head"]).font = Font(bold=True, size=13)
    row += 2
    for g in rows_of(items):
        tallest = 0
        for col, (s, p) in zip(COLS, g):
            ws.cell(row=row, column=col, value=caption(s, labels)).font = Font(bold=True)
            img = picture(p, WIDE if len(g) == 1 else PAIR)
            ws.add_image(img, ws.cell(row=row + 1, column=col).coordinate)
            tallest = max(tallest, img.height)
        row += 1 + tallest // ROW_PX + 2
    for s in missing:
        cell(ws, row, 2, caption(s, labels), bold=True)
        cell(ws, row + 1, 2, labels["no_image"])
        row += 3
    return row


def case_block(ws, c, evidence: Path, row, a, labels, anchors) -> int:
    anchors[c["no"]] = row
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=8)
    ws.cell(row=row, column=2, value=f"{c['no']}  {scrub(c['title'])}").font = Font(bold=True, size=14)
    for col in range(2, 10):
        ws.cell(row=row, column=col).fill = BAND
    cell(ws, row, 9, c["result"], bold=True, fill=FILL.get(c["result"]))
    x = ws.cell(row=row + 1, column=2, value=labels["back"])
    x.hyperlink, x.font = f"#'{labels['summary_tab']}'!A1", LINK
    row += 3
    info = [(labels["result"], f"{c['result']}  ({labels['steps_passed'].format(p=c['_p'], n=c['_n'])})"),
            (labels["tickets"], c.get("tickets", "")), (labels["env"], a.env), (labels["date"], a.date),
            (labels["tested_by"], a.tester), (labels["expected"], scrub(c.get("expected"))),
            (labels["actual"], scrub(outcome(c)))]
    for k, v in (kv for kv in info if kv[1]):
        cell(ws, row, 2, k, bold=True)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=9)
        x = cell(ws, row, 3, v)
        if k == labels["result"]:
            x.fill, x.font = PatternFill("solid", fgColor=FILL.get(c["result"], "FFFFFF")), Font(bold=True)
        fit(ws, row, [(v, 150)])
        row += 1
    row = step_table(ws, c, row + 1, labels)
    return shot_grid(ws, c, evidence / c["folder"], row, labels) + 2


def restyle(wb, font):
    for ws in wb:
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.page_setup.orientation = 1, 0, "landscape"
        if not font:
            continue
        for c in (c for r in ws.iter_rows() for c in r if c.value is not None):
            f = c.font
            c.font = Font(name=font, size=14 if not f.sz or f.sz <= 11 else f.sz + 4, bold=f.b, color=f.color, underline=f.u)


def case_tabs(wb, cases, evidence, a, labels, anchors):
    tabs: dict = {}
    for c in cases:
        if c["_tab"] not in tabs:
            ws = wb.create_sheet(c["_tab"])
            for col, w in zip("BCDEFGHI", (10, 12, 40, 34, 34, 16, 12, 14)):
                ws.column_dimensions[col].width = w
            ws.freeze_panes = "A2"
            tabs[c["_tab"]] = {"ws": ws, "row": 2, "results": []}
        t = tabs[c["_tab"]]
        t["row"] = case_block(t["ws"], c, evidence, t["row"], a, labels, anchors)
        t["results"].append(c["result"])
    for t in tabs.values():
        t["ws"].sheet_properties.tabColor = FILL.get(next((s for s in WORST if s in t["results"]), "PASS"))


def build(evidence: Path, out: Path, a, labels) -> Workbook:
    cases = load_cases(evidence, a)
    env = read(evidence / "environment.csv") if (evidence / "environment.csv").exists() else []
    a.tester = a.tester or default_tester(labels)
    wb = Workbook()
    first = wb.active
    opened = wb.create_sheet(labels["open_tab"])
    anchors: dict = {}
    case_tabs(wb, cases, evidence, a, labels, anchors)
    summary(first, cases, env, a, labels, anchors)
    open_items(opened, cases, labels, anchors)
    restyle(wb, labels.get("font"))
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return wb


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("evidence", help="evidence/ folder (index.csv + environment.csv + <folder>/steps.csv)")
    ap.add_argument("--out", required=True, help=".xlsx to write")
    ap.add_argument("--title", default="QA Test Report", help="Summary B2")
    ap.add_argument("--env", default="DEV", help="the environment tested, e.g. DEV · UAT · Non-Prod · PROD")
    ap.add_argument("--date", required=True, help='the real run date, e.g. "16 ธ.ค. 2569" or "OCT 27, 2026"')
    ap.add_argument("--tester", help="who tested; default: the team from git config (qa.org or remote owner, qa.team, user.name)")
    ap.add_argument("--only-sheets", nargs="*", help="keep only cases whose sheet is listed (split one run into several workbooks)")
    ap.add_argument("--labels", help="JSON file overriding the words and font (keys: " + ", ".join(LABELS) + ")")
    ap.add_argument("--draft", action="store_true", help="build even when a step has no evidence or a file is missing")
    a = ap.parse_args()
    labels = {**LABELS, **(json.loads(Path(inside_work(a.labels, "labels")).read_text(encoding="utf-8")) if a.labels else {})}
    out = Path(inside_work(a.out, "output"))
    wb = build(Path(inside_work(a.evidence, "evidence dir")), out, a, labels)
    print(out, out.stat().st_size, "bytes,", len(wb.sheetnames), "sheets")


if __name__ == "__main__":
    main()
