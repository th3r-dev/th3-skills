#!/usr/bin/env python3
"""Timesheet JSON -> Man-days Evaluation Markdown, rendered by doc-style's build_doc.py.

    uv run --no-project python scripts/manday.py timesheet.json -o work/manday/manday-2569-08.md
    uv run --no-project python scripts/manday.py --selftest

The JSON schema is references/timesheet-schema.md. Subtotals per project and the grand total are computed
here, never typed into the JSON. The table is a pandoc grid table: the date cell spans its day's rows and
each total label spans the first five columns. Column widths keep fixed proportions and grow until no line
wraps, because pandoc joins wrapped lines with a space and that would split a Thai word.
"""
import argparse
import datetime as dt
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[3]

TITLE = "Timesheet บันทึกและประเมินงาน (Man-days Evaluation)"
CRITERIA = "1 Man-day = 1 ชั่วโมง"
ESTIMATED = "ประเมินเวลา"
DOW = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."]
HEAD = ["วันที่", "รายการงาน (Task / Feature)", "โปรเจค", "กิจกรรม", "ผู้รับผิดชอบ", "Man-days", "สถานะ / หมายเหตุ"]
BASE = [11, 38, 7, 10, 14, 8, 12]
SPAN = 5
ORDERED = re.compile(r"^(\d+)([.)]\s)")


def width(text: str) -> int:
    return sum(0 if unicodedata.category(c) in ("Mn", "Me", "Cf")
               else 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def lines(value) -> list[str]:
    if value is None or value == "":
        return []
    items = value if isinstance(value, list) else str(value).split("\n")
    out = [str(i).replace("\\", "\\\\").replace("|", "\\|") for i in items]
    out = [ORDERED.sub(r"\1\\\2", line) if ORDERED.match(line) else f"\\{line}" if line[:1] in "-+*#>" else line
           for line in out]
    return [line + "\\" for line in out[:-1]] + out[-1:]


def number(value: float) -> str:
    return f"{round(value, 2):g}"


def dow(day: dict) -> str:
    if day.get("dow"):
        return day["dow"].strip("()")
    if day.get("date_iso"):
        return DOW[dt.date.fromisoformat(day["date_iso"]).weekday()]
    return ""


def load_row(row: dict, where: str, projects: dict, owner: str) -> tuple[str, float, list[list[str]]]:
    md = row.get("manday")
    if isinstance(md, bool) or not isinstance(md, (int, float)) or md < 0:
        raise ValueError(f"{where}: manday must be a number >= 0, got {md!r}")
    code = row.get("project", "")
    if projects and code not in projects:
        raise ValueError(f"{where}: project {code!r} is not in projects[]")
    note = lines(row.get("note")) or ([ESTIMATED] if row.get("estimated") else [])
    cells = [lines(row.get("task")), lines(projects.get(code, {}).get("column_label", code)),
             lines(row.get("activity")), lines(row.get("responsible") or owner), [number(md)], note]
    return code, md, cells


def load(data: dict) -> tuple[list[dict], list[tuple[str, str]]]:
    """rows grouped by day, and the (label, total) summary lines in order"""
    if not data.get("days"):
        raise ValueError("timesheet has no days")
    owner = data.get("responsible") or data.get("maker") or "-"
    projects = {p["code"]: p for p in data.get("projects", [])}
    order = list(projects)
    totals: dict[str, float] = {}
    groups = []
    for d, day in enumerate(data["days"], 1):
        if not day.get("rows"):
            raise ValueError(f"day {d} ({day.get('date', '?')}) has no rows")
        rows = []
        for r, row in enumerate(day["rows"], 1):
            code, md, cells = load_row(row, f"day {d} row {r}", projects, owner)
            if code not in order:
                order.append(code)
            totals[code] = totals.get(code, 0) + md
            rows.append(cells)
        date = str(day.get("date") or "-").split("\n") + ([f"({dow(day)})"] if dow(day) else [])
        groups.append({"date": lines(date), "rows": rows})
    summary = [(f"รวม {projects.get(c, {}).get('subtotal_label', c)}", number(totals[c])) for c in order]
    summary.append(("รวมทั้งสิ้น", number(sum(totals.values()))))
    return groups, summary


def column_widths(groups: list[dict], summary: list[tuple[str, str]]) -> list[int]:
    need = [width(h) for h in HEAD]
    for g in groups:
        need[0] = max([need[0], *map(width, g["date"])])
        for row in g["rows"]:
            for c, cell in enumerate(row, 1):
                need[c] = max([need[c], *map(width, cell)])
    for label, value in summary:
        need[SPAN] = max(need[SPAN], width(value))
    scale = max(n / b for n, b in zip(need, BASE))
    cols = [math.ceil(b * scale) for b in BASE]
    span = sum(cols[:SPAN]) + 3 * (SPAN - 1)
    longest = max(width(label) for label, _ in summary)
    if longest > span:
        cols[1] += longest - span
    return cols


def pad(text: str, w: int) -> str:
    return f" {text}{' ' * (w - width(text))} "


def content(cells: list[list[str]], widths: list[int]) -> list[str]:
    height = max(1, *(len(c) for c in cells))
    return ["|" + "|".join(pad(c[i] if i < len(c) else "", w) for c, w in zip(cells, widths)) + "|"
            for i in range(height)]


def rule(widths: list[int], char: str = "-", open_first: bool = False) -> str:
    first = " " * (widths[0] + 2) if open_first else char * (widths[0] + 2)
    return ("|" if open_first else "+") + first + "+" + "+".join(char * (w + 2) for w in widths[1:]) + "+"


def grid(groups: list[dict], summary: list[tuple[str, str]]) -> str:
    cols = column_widths(groups, summary)
    out = [rule(cols), *content([[h] for h in HEAD], cols), rule(cols, "=")]
    for g in groups:
        for i, row in enumerate(g["rows"]):
            out += content([g["date"] if i == 0 else [], *row], cols)
            out.append(rule(cols, open_first=i < len(g["rows"]) - 1))
    span = [sum(cols[:SPAN]) + 3 * (SPAN - 1), *cols[SPAN:]]
    for label, value in summary:
        out += content([[label], [value], []], span)
        out.append(rule(cols))
    return "\n".join(out)


def kv_table(rows: list[tuple[str, str]]) -> str:
    return "\n".join(["| | |", "|---|------|", *(f"| {k} | {v} |" for k, v in rows)])


def render(data: dict) -> str:
    version = data.get("version")
    maker = data.get("maker") or "-"
    groups, summary = load(data)
    front = {"title": data.get("title", TITLE), "subtitle": data.get("month_label"), "author": maker,
             "date": data.get("date"), "version": version, "cover": "false"}
    header = [("ผู้จัดทำ", maker), ("ประจำเดือน", data.get("month_label") or "-")]
    if data.get("scope"):
        header.append(("ขอบเขต", data["scope"]))
    header.append(("เกณฑ์การประเมิน", data.get("criteria", CRITERIA)))
    revisions = data.get("revisions") or ([{"version": version, "date": data.get("date") or "-",
                                            "author": maker, "detail": "ฉบับแรก"}] if version else [])
    revision_rows = [f"| {(r.get('mark', '') + ' ').lstrip()}{r['version']} | {r.get('date', '-')} | "
                     f"{r.get('author', maker)} | {r.get('detail', '-')} |" for r in revisions]
    meta = "\n".join(f'{k}: "{v}"' for k, v in front.items() if v)
    history = ["\n".join(["| Version | วันที่ | ผู้เขียน | รายละเอียด |", "|---|---|---|------|", *revision_rows]),
               "Table: ประวัติการแก้ไข"] if revisions else []
    return "\n\n".join([
        f"---\n{meta}\n---",
        kv_table(header),
        *history,
        grid(groups, summary),
    ]) + "\n"


SAMPLE = {
    "maker": "ทดสอบ นามสมมุติ", "month_label": "สิงหาคม 2569 (7 - 8 ส.ค. 2569)", "version": "v1.0",
    "projects": [{"code": "PA", "subtotal_label": "ระบบตัวอย่าง A (PA)"},
                 {"code": "PB", "subtotal_label": "ระบบตัวอย่าง B (PB)"}],
    "days": [
        {"date": "7 ส.ค. 2569", "date_iso": "2026-08-07", "rows": [
            {"task": ["- ทดสอบ API ที่ Dev Environment", "- เตรียมแผน E2E Test"], "project": "PA",
             "activity": "ทดสอบ", "manday": 6},
            {"task": "- เขียนเอกสาร | สรุปผล", "project": "PB", "activity": "เอกสาร", "manday": 1.5,
             "estimated": True}]},
        {"date": "8 ส.ค. 2569", "dow": "(ส.)", "rows": [
            {"task": "- ประสานงานทีม", "project": "PA", "activity": "ประสานงาน", "manday": 0.25}]},
    ],
}


def selftest() -> None:
    groups, summary = load(SAMPLE)
    assert summary == [("รวม ระบบตัวอย่าง A (PA)", "6.25"), ("รวม ระบบตัวอย่าง B (PB)", "1.5"),
                       ("รวมทั้งสิ้น", "7.75")], summary
    assert groups[0]["date"] == ["7 ส.ค. 2569\\", "(ศ.)"]
    assert lines(["- a", "b"]) == ["\\- a\\", "b"] and lines("1. x") == ["1\\. x"] and lines("12 ส.ค.") == ["12 ส.ค."] and groups[1]["date"][1] == "(ส.)"
    assert groups[0]["rows"][1][5] == [ESTIMATED] and groups[0]["rows"][1][0] == ["\\- เขียนเอกสาร \\| สรุปผล"]
    table = grid(groups, summary).splitlines()
    assert len({width(line) for line in table}) == 1, "grid lines differ in width"
    assert table[-1].startswith("+") and any(line.startswith("|  ") and "+" in line for line in table)
    assert width("ที่") == 1 and width("ทดสอบ") == 5
    md = render(SAMPLE)
    plain = render({k: v for k, v in SAMPLE.items() if k != "version"})
    assert "version" not in plain and "ประวัติการแก้ไข" not in plain and 'cover: "false"' in plain
    assert 'version: "v1.0"' in md and "| v1.0 |" in md and "**" not in md
    for bad, msg in (({"days": []}, "no days"),
                     ({"days": [{"rows": [{"manday": "8"}]}]}, "manday"),
                     ({"projects": [{"code": "PA"}], "days": [{"rows": [{"project": "X", "manday": 1}]}]}, "projects")):
        try:
            load(bad)
        except ValueError as err:
            assert msg in str(err), err
            continue
        raise AssertionError(bad)
    print("selftest ok")


def local_path(path: Path) -> Path:
    """an input or output path must sit under the working directory or the installed skills"""
    resolved = path.resolve()
    if not any(resolved.is_relative_to(root) for root in (Path.cwd().resolve(), SKILLS)):
        sys.exit(f"{path}: outside the working directory and the skills folder")
    return resolved


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", type=Path, nargs="?", help="timesheet JSON (references/timesheet-schema.md)")
    ap.add_argument("-o", "--out", type=Path, help="Markdown to write (default: beside the JSON, .md)")
    ap.add_argument("--selftest", action="store_true", help="check totals, spans and grid widths, then exit")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.src is None:
        ap.error("src is required")
    src = local_path(args.src)
    try:
        md = render(json.loads(src.read_text(encoding="utf-8")))
    except (ValueError, KeyError) as err:
        sys.exit(f"{args.src}: {err}")
    out = local_path(args.out or src.with_suffix(".md"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
