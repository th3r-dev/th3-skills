#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Find what a feature's test design does not cover, and why past defects got through.

    uv run coverage.py <feature>.toon [--out gaps.md]
    uv run coverage.py --selftest

The model is TOON tabular blocks, one per table (values with a comma go in double quotes):

    states[n]{id,name,type}:                    type initial | active | decision | terminal | terminal*
    transitions[n]{id,from,event,guard,to,rule}: rule R2 main | R3 alternative | R4 valid | R5 invalid
    conditions[n]{id,name,values}:              values split by '|'
    rules[n]{id,when,outcome}:                  decision-table row, when = C1=yes;C2=no
    cases[n]{id,tsi,covers,data,expected}:      covers = TR ids and/or a rule id, split by ';'
    defects[n]{id,summary,hit}:                 hit = the model ids the defect went through, split by ';'
    questions[n]{id,ask,owner,status}:          status open | answered | bug | blocker

Exits 0 only when nothing is uncovered, no question is open and every defect has a covering case.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import tempfile
from pathlib import Path

HEADER = re.compile(r"^(\w+)\[(\d+)\]\{([^}]*)\}:\s*$")


def parse(text: str) -> dict[str, list[dict]]:
    tables: dict[str, list[dict]] = {}
    name, cols = None, []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = HEADER.match(raw.strip())
        if m:
            name, cols = m.group(1), [c.strip() for c in m.group(3).split(",")]
            tables[name] = []
            continue
        if name and raw[:1] in " \t":
            vals = next(csv.reader([raw.strip()], skipinitialspace=True))
            tables[name].append(dict(zip(cols, (v.strip() for v in vals + [""] * (len(cols) - len(vals))))))
    return tables


def split(v: str, sep: str = ";") -> list[str]:
    return [s.strip() for s in (v or "").split(sep) if s.strip()]


def analyse(m: dict[str, list[dict]]) -> dict[str, list[str]]:
    states = {s["id"]: s for s in m.get("states", [])}
    trs = m.get("transitions", [])
    conds = {c["id"]: split(c.get("values", ""), "|") for c in m.get("conditions", [])}
    rules = {r["id"]: r for r in m.get("rules", [])}
    cases = m.get("cases", [])
    known = set(states) | {t["id"] for t in trs} | set(conds) | set(rules)
    out: dict[str, list[str]] = {k: [] for k in ("model", "uncovered", "cases", "defects", "questions")}

    initial = [s for s in states.values() if s.get("type") == "initial"]
    if states and len(initial) != 1:
        out["model"].append(f"{len(initial)} initial states; a flow has exactly one")
    for sid, s in states.items():
        kind = s.get("type", "")
        if kind != "initial" and not any(t["to"] == sid and t.get("rule") != "R5" for t in trs):
            out["model"].append(f"{sid} {s['name']}: no way in")
        if not kind.startswith("terminal") and not any(t["from"] == sid and t.get("rule") != "R5" for t in trs):
            out["model"].append(f"{sid} {s['name']}: no way out and not terminal")
    seen_keys: dict[tuple, str] = {}
    for t in trs:
        for end in ("from", "to"):
            if t[end] not in states:
                out["model"].append(f"{t['id']}: {end} state {t[end]} is not in states")
        key = (t["from"], t["event"], t.get("guard", ""))
        if key in seen_keys and t.get("rule") != "R5":
            out["model"].append(f"{t['id']} and {seen_keys[key]}: same state, event and guard")
        seen_keys.setdefault(key, t["id"])
    if not any(t.get("rule") == "R5" for t in trs) and trs:
        out["model"].append("no R5 invalid transition: nothing checks that the system blocks an illegal move")
    for rid, r in rules.items():
        for pair in split(r.get("when", "")):
            cid, _, val = pair.partition("=")
            if cid.strip() not in conds:
                out["model"].append(f"{rid}: condition {cid.strip()} is not in conditions")
            elif val.strip() not in conds[cid.strip()]:
                out["model"].append(f"{rid}: {cid.strip()}={val.strip()} is not one of {'|'.join(conds[cid.strip()])}")

    covered = set()
    for c in cases:
        ids = split(c.get("covers", ""))
        if not ids:
            out["cases"].append(f"{c['id']}: covers nothing in the model")
        for i in ids:
            if i not in known:
                out["cases"].append(f"{c['id']}: covers {i}, which is not in the model")
        if not c.get("expected"):
            out["cases"].append(f"{c['id']}: no Expected")
        if not c.get("data"):
            out["cases"].append(f"{c['id']}: no example data")
        covered.update(ids)
    for r in rules.values():
        if r["id"] in covered:
            covered.update(cid.partition("=")[0].strip() + "=" + cid.partition("=")[2].strip() for cid in split(r["when"]))
    for t in trs:
        if t["id"] not in covered:
            label = "negative case (system must block)" if t.get("rule") == "R5" else "case"
            out["uncovered"].append(f"{t['id']} {t['from']} -[{t['event']}]-> {t['to']} ({t.get('rule', '')}): no {label}")
    for rid in rules:
        if rid not in covered:
            out["uncovered"].append(f"{rid} {rules[rid]['when']} -> {rules[rid].get('outcome', '')}: no case")
    for cid, vals in conds.items():
        for v in vals:
            if f"{cid}={v}" not in covered:
                out["uncovered"].append(f"{cid}={v}: no covered decision rule uses this value")

    for d in m.get("defects", []):
        hit = split(d.get("hit", ""))
        missing = [h for h in hit if h not in known]
        blind = [h for h in hit if h in known and h not in covered]
        if not hit:
            out["defects"].append(f"{d['id']} {d['summary']}: root cause unknown, `hit` is empty")
        elif missing:
            out["defects"].append(f"{d['id']} {d['summary']}: business gap, {', '.join(missing)} not in the model")
        elif blind:
            out["defects"].append(f"{d['id']} {d['summary']}: design gap, no case for {', '.join(blind)}")
    for q in m.get("questions", []):
        if q.get("status", "open") in ("open", ""):
            out["questions"].append(f"{q['id']} ({q.get('owner') or 'BA/PM/PO'}): {q['ask']}")
    return out


TITLES = {"model": "Business model", "uncovered": "Not covered by any case", "cases": "Cases",
          "defects": "Defects the design let through", "questions": "Open questions (unanswered → bug or blocker)"}


def report(out: dict[str, list[str]]) -> str:
    total = sum(len(v) for v in out.values())
    lines = [f"# Test design gaps: {total}", ""]
    for k, items in out.items():
        lines.append(f"## {TITLES[k]} ({len(items)})")
        lines += [f"- {i}" for i in items] or ["- none"]
        lines.append("")
    return "\n".join(lines)


SAMPLE = """states[4]{id,name,type}:
  ST-01,Draft,initial
  ST-02,Submitted,active
  ST-03,Returned,active
  ST-04,Cancelled,terminal
transitions[5]{id,from,event,guard,to,rule}:
  TR-01,ST-01,submit,balanced volumes,ST-02,R2
  TR-02,ST-02,return,reviewer role,ST-03,R3
  TR-03,ST-03,cancel,,ST-04,R2
  TR-04,ST-03,resubmit,,ST-02,R3
  TR-05,ST-04,edit,,ST-02,R5
conditions[2]{id,name,values}:
  C1,volumes balance,yes|no
  C2,tax right valid for movement,yes|no
rules[3]{id,when,outcome}:
  DT-01,C1=yes;C2=yes,accepted
  DT-02,C1=no;C2=yes,rejected 422
  DT-03,C1=yes;C2=no,rejected 422
cases[3]{id,tsi,covers,data,expected}:
  TS_001,TSI-001,TR-01;DT-01,"doc ทดสอบ-01, 100 L in, 100 L out",status reads 'Submitted'
  TS_002,TSI-002,TR-02;TR-03,doc ทดสอบ-02,event log reads 'cancelled'
  TS_003,TSI-003,TR-99,,
defects[3]{id,summary,hit}:
  BUG-1,unbalanced volumes accepted,DT-02
  BUG-2,cancel twice creates two events,TR-03
  BUG-3,partner role can return,ST-02;ROLE-PARTNER
questions[2]{id,ask,owner,status}:
  Q1,Can a returned document be edited after cancel?,BA,open
  Q2,Is resubmit limited?,PO,answered
"""


def selftest() -> int:
    out = analyse(parse(SAMPLE))
    joined = {k: "\n".join(v) for k, v in out.items()}
    assert "TR-04" in joined["uncovered"] and "TR-05" in joined["uncovered"], joined["uncovered"]
    assert "negative case" in joined["uncovered"], joined["uncovered"]
    assert "DT-02" in joined["uncovered"] and "C1=no" in joined["uncovered"], joined["uncovered"]
    assert "C1=yes: no covered" not in joined["uncovered"], joined["uncovered"]
    assert "TR-99" in joined["cases"] and "TS_003: no Expected" in joined["cases"], joined["cases"]
    assert "BUG-1" in joined["defects"] and "design gap" in joined["defects"], joined["defects"]
    assert "BUG-2" not in joined["defects"], joined["defects"]
    assert "business gap, ROLE-PARTNER" in joined["defects"], joined["defects"]
    assert "Q1" in joined["questions"] and "Q2" not in joined["questions"], joined["questions"]
    assert not out["model"], out["model"]
    broken = parse("states[2]{id,name,type}:\n  ST-01,A,initial\n  ST-02,B,active\n"
                   "transitions[1]{id,from,event,guard,to,rule}:\n  TR-01,ST-01,go,,ST-02,R2\n")
    model = "\n".join(analyse(broken)["model"])
    assert "ST-02 B: no way out" in model and "no R5" in model, model
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "f.toon"
        p.write_text(SAMPLE, encoding="utf-8")
        assert "# Test design gaps:" in report(analyse(parse(p.read_text(encoding="utf-8"))))
    print("selftest ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.model:
        ap.error("model file required")
    out = analyse(parse(a.model.read_text(encoding="utf-8")))
    text = report(out)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if not any(out.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
