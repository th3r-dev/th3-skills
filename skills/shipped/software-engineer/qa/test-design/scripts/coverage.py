#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Find what a feature's test design does not cover, and why past defects got through.

    uv run coverage.py <feature>.toon [--out gaps.md]
    uv run coverage.py --selftest

The model is TOON tabular blocks, one per table (values with a comma go in double quotes; ids are
unique inside one feature file):

    actors[n]{id,name}:                          optional; then every transition names its actor
    states[n]{id,name,type}:                     type initial | active | decision | terminal | terminal*
    transitions[n]{id,from,event,guard,to,rule,actor}: rule R2 main | R3 alternative | R4 valid | R5 invalid
    conditions[n]{id,name,values}:               values split by '|', edges included (BVA)
    rules[n]{id,when,outcome}:                   decision-table row, when = C1=yes;C2=no; outcome
                                                 `impossible` keeps the row but needs no case
    cases[n]{id,tsi,covers,data,expected}:       covers = TR / DT ids and C1=value, split by ';'
    defects[n]{id,summary,hit,was}:              hit = the model ids it went through; was = the root
                                                 cause found at triage (business | design), kept after the fix
    questions[n]{id,ask,owner,status}:           status open | blocker | answered | bug

Exit 0: no gap, no open question. 2: no gap, questions still open. 1: gaps.
Paths must sit inside the folder the script runs from.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import tempfile
from pathlib import Path

HEADER = re.compile(r"^(\w+)\[(\d+)\]\{([^}]*)\}:\s*$")
TSI = re.compile(r"^TSI-\d{3}$")
SECTIONS = ("model", "uncovered", "cases", "defects")
TITLES = {"model": "Business model", "uncovered": "Not covered by any case", "cases": "Cases",
          "defects": "Defects the design still lets through", "trace": "Defect trace (root cause)",
          "questions": "Open questions (blockers first; unanswered at test time → bug or blocker)"}


def parse(text: str) -> tuple[dict[str, list[dict]], list[str]]:
    tables: dict[str, list[dict]] = {}
    declared: dict[str, int] = {}
    name, cols = None, []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = HEADER.match(raw.strip())
        if m:
            name, cols = m.group(1), [c.strip() for c in m.group(3).split(",")]
            tables[name], declared[name] = [], int(m.group(2))
        elif name and raw[:1] in " \t":
            vals = next(csv.reader([raw.strip()], skipinitialspace=True))
            tables[name].append(dict(zip(cols, (v.strip() for v in vals + [""] * (len(cols) - len(vals))))))
    counts = [f"{t}[{n}] declares {n} rows, has {len(tables[t])}" for t, n in declared.items() if n != len(tables[t])]
    return tables, counts


def split(v: str, sep: str = ";") -> list[str]:
    return [s.strip() for s in (v or "").split(sep) if s.strip()]


def pairs(when: str) -> list[str]:
    return ["=".join(p.strip() for p in item.partition("=")[::2]) for item in split(when)]


class Model:
    def __init__(self, tables: dict[str, list[dict]]):
        self.actors = {a["id"] for a in tables.get("actors", [])}
        self.states = {s["id"]: s for s in tables.get("states", [])}
        self.trs = tables.get("transitions", [])
        self.conds = {c["id"]: split(c.get("values", ""), "|") for c in tables.get("conditions", [])}
        self.rules = {r["id"]: r for r in tables.get("rules", [])}
        self.cases = tables.get("cases", [])
        self.defects = tables.get("defects", [])
        self.questions = tables.get("questions", [])
        values = {f"{c}={v}" for c, vs in self.conds.items() for v in vs}
        self.known = set(self.states) | {t["id"] for t in self.trs} | set(self.conds) | set(self.rules) | values | self.actors
        self.covered = self._covered()

    def _covered(self) -> set[str]:
        covered = {i for c in self.cases for i in split(c.get("covers", ""))}
        for rid in list(covered):
            if rid in self.rules:
                covered.update(pairs(self.rules[rid].get("when", "")))
        for t in self.trs:
            if t["id"] in covered and t.get("actor"):
                covered.add(t["actor"])
        return covered


def check_states(m: Model) -> list[str]:
    out = []
    initial = [s for s in m.states.values() if s.get("type") == "initial"]
    if m.states and len(initial) != 1:
        out.append(f"{len(initial)} initial states; a flow has exactly one")
    for sid, s in m.states.items():
        kind = s.get("type", "")
        legal_in = [t for t in m.trs if t["to"] == sid and t.get("rule") != "R5"]
        legal_out = [t for t in m.trs if t["from"] == sid and t.get("rule") != "R5"]
        if kind != "initial" and not legal_in:
            out.append(f"{sid} {s['name']}: no way in")
        if not kind.startswith("terminal") and not legal_out:
            out.append(f"{sid} {s['name']}: no way out and not terminal")
        if kind == "terminal" and legal_out:
            out.append(f"{sid} {s['name']}: terminal but {', '.join(t['id'] for t in legal_out)} leave it (use terminal* or R5)")
    return out


def check_transitions(m: Model) -> list[str]:
    out, seen = [], {}
    for t in m.trs:
        out += [f"{t['id']}: {end} state {t[end]} is not in states" for end in ("from", "to") if t[end] not in m.states]
        if m.actors and t.get("actor") not in m.actors:
            out.append(f"{t['id']}: actor {t.get('actor') or '(none)'} is not in actors")
        key = (t["from"], t["event"], t.get("guard", ""))
        if t.get("rule") != "R5" and key in seen and seen[key]["to"] == t["to"]:
            out.append(f"{t['id']} and {seen[key]['id']}: same state, event, guard and target")
        seen.setdefault(key, t)
    if m.trs and not any(t.get("rule") == "R5" for t in m.trs):
        out.append("no R5 invalid transition: nothing checks that the system blocks an illegal move")
    return out


def check_rules(m: Model) -> list[str]:
    out = []
    for rid, r in m.rules.items():
        for pair in pairs(r.get("when", "")):
            cid, _, val = pair.partition("=")
            if cid not in m.conds:
                out.append(f"{rid}: condition {cid} is not in conditions")
            elif val not in m.conds[cid]:
                out.append(f"{rid}: {pair} is not one of {'|'.join(m.conds[cid])}")
    return out


def check_cases(m: Model) -> list[str]:
    out = []
    for c in m.cases:
        ids = split(c.get("covers", ""))
        if not ids:
            out.append(f"{c['id']}: covers nothing in the model")
        out += [f"{c['id']}: covers {i}, which is not in the model" for i in ids if i not in m.known]
        if not TSI.match(c.get("tsi", "")):
            out.append(f"{c['id']}: scenario id {c.get('tsi') or '(none)'} is not TSI-nnn")
        out += [f"{c['id']}: no {label}" for field, label in (("expected", "Expected"), ("data", "example data"))
                if not c.get(field)]
    return out


def check_uncovered(m: Model) -> list[str]:
    out = []
    for t in m.trs:
        if t["id"] not in m.covered:
            label = "negative case (system must block)" if t.get("rule") == "R5" else "case"
            out.append(f"{t['id']} {t['from']} -[{t['event']}]-> {t['to']} ({t.get('rule', '')}): no {label}")
    live = {rid: r for rid, r in m.rules.items() if r.get("outcome", "").strip().lower() != "impossible"}
    out += [f"{rid} {r['when']} -> {r.get('outcome', '')}: no case" for rid, r in live.items() if rid not in m.covered]
    out += [f"{c}={v}: no case or covered rule uses this value" for c, vs in m.conds.items() for v in vs
            if f"{c}={v}" not in m.covered]
    out += [f"actor {a}: no case covers a transition this actor makes" for a in sorted(m.actors) if a not in m.covered]
    return out


def check_defects(m: Model) -> tuple[list[str], list[str]]:
    gaps, trace = [], []
    for d in m.defects:
        hit = split(d.get("hit", ""))
        was = f" (triage: {d['was']} gap)" if d.get("was") else ""
        missing = [h for h in hit if h not in m.known]
        blind = [h for h in hit if h in m.known and h not in m.covered]
        if not hit:
            gaps.append(f"{d['id']} {d['summary']}: root cause unknown, `hit` is empty")
        elif missing:
            gaps.append(f"{d['id']} {d['summary']}: business gap, {', '.join(missing)} not in the model")
        elif blind:
            gaps.append(f"{d['id']} {d['summary']}: design gap, no case for {', '.join(blind)}")
        else:
            by = sorted(c["id"] for c in m.cases if set(split(c.get("covers", ""))) & set(hit))
            trace.append(f"{d['id']} {d['summary']}{was}: now covered by {', '.join(by) or 'a covered rule'}")
    return gaps, trace


def open_questions(m: Model) -> list[str]:
    rows = [q for q in m.questions if q.get("status", "open") in ("open", "blocker", "")]
    rows.sort(key=lambda q: q.get("status") != "blocker")
    return [f"{'BLOCKER ' if q.get('status') == 'blocker' else ''}{q['id']} ({q.get('owner') or 'BA/PM/PO'}): {q['ask']}"
            for q in rows]


def analyse(tables: dict[str, list[dict]], counts: list[str] | None = None) -> dict[str, list[str]]:
    m = Model(tables)
    defects, trace = check_defects(m)
    return {
        "model": (counts or []) + check_states(m) + check_transitions(m) + check_rules(m),
        "uncovered": check_uncovered(m), "cases": check_cases(m), "defects": defects,
        "trace": trace, "questions": open_questions(m),
    }


def verdict(out: dict[str, list[str]]) -> int:
    if any(out[k] for k in SECTIONS):
        return 1
    return 2 if out["questions"] else 0


def report(out: dict[str, list[str]]) -> str:
    gaps = sum(len(out[k]) for k in SECTIONS)
    lines = [f"# Test design gaps: {gaps} · open questions: {len(out['questions'])}", ""]
    for k in (*SECTIONS, "trace", "questions"):
        lines.append(f"## {TITLES[k]} ({len(out[k])})")
        lines += [f"- {i}" for i in out[k]] or ["- none"]
        lines.append("")
    return "\n".join(lines)


SAMPLE = """actors[2]{id,name}:
  A-STAFF,counter staff
  A-OWNER,owner
states[4]{id,name,type}:
  ST-01,Draft,initial
  ST-02,Submitted,active
  ST-03,Returned,active
  ST-04,Cancelled,terminal
transitions[6]{id,from,event,guard,to,rule,actor}:
  TR-01,ST-01,submit,balanced volumes,ST-02,R2,A-STAFF
  TR-02,ST-02,return,reviewer role,ST-03,R3,A-STAFF
  TR-03,ST-03,cancel,,ST-04,R2,A-STAFF
  TR-04,ST-03,resubmit,,ST-02,R3,A-OWNER
  TR-05,ST-04,edit,,ST-02,R5,A-STAFF
  TR-06,ST-03,cancel,,ST-02,R3,A-STAFF
conditions[2]{id,name,values}:
  C1,volumes balance,yes|no
  C2,tax right valid for movement,yes|no
rules[4]{id,when,outcome}:
  DT-01,C1=yes;C2=yes,accepted
  DT-02,C1=no;C2=yes,rejected 422
  DT-03,C1=yes;C2=no,rejected 422
  DT-04,C1=no;C2=no,impossible
cases[3]{id,tsi,covers,data,expected}:
  TS_001,TSI-001,TR-01;DT-01,"doc ทดสอบ-01, 100 L in, 100 L out",status reads 'Submitted'
  TS_002,TSI-002,TR-02;TR-03,doc ทดสอบ-02,event log reads 'cancelled'
  TS_003,X,TR-99,,
defects[3]{id,summary,hit,was}:
  BUG-1,unbalanced volumes accepted,DT-02,
  BUG-2,cancel twice creates two events,TR-03,design
  BUG-3,partner role can return,ST-02;ROLE-PARTNER,
questions[3]{id,ask,owner,status}:
  Q1,Can a returned document be edited after cancel?,BA,open
  Q2,Is resubmit limited?,PO,answered
  Q3,Notes contradict on prepayment,PO,blocker
"""


def selftest() -> int:
    tables, counts = parse(SAMPLE)
    out = analyse(tables, counts)
    j = {k: "\n".join(v) for k, v in out.items()}
    assert "TR-04" in j["uncovered"] and "negative case" in j["uncovered"], j["uncovered"]
    assert "DT-02" in j["uncovered"] and "C1=no: no case" in j["uncovered"], j["uncovered"]
    assert "DT-04" not in j["uncovered"] and "C1=yes: no case" not in j["uncovered"], j["uncovered"]
    assert "actor A-OWNER" in j["uncovered"] and "actor A-STAFF" not in j["uncovered"], j["uncovered"]
    assert "TR-99" in j["cases"] and "TS_003: no Expected" in j["cases"] and "TSI-nnn" in j["cases"], j["cases"]
    assert "BUG-1" in j["defects"] and "design gap" in j["defects"], j["defects"]
    assert "business gap, ROLE-PARTNER" in j["defects"], j["defects"]
    assert "BUG-2" in j["trace"] and "triage: design gap" in j["trace"] and "TS_002" in j["trace"], j["trace"]
    assert out["questions"][0].startswith("BLOCKER Q3") and "Q2" not in j["questions"], out["questions"]
    assert not out["model"], out["model"]
    assert verdict(out) == 1
    broken, counts = parse("states[3]{id,name,type}:\n  ST-01,A,initial\n  ST-02,B,active\n"
                           "transitions[2]{id,from,event,guard,to,rule}:\n  TR-01,ST-01,go,,ST-02,R2\n"
                           "  TR-02,ST-01,go,,ST-02,R3\n")
    model = "\n".join(analyse(broken, counts)["model"])
    assert "declares 3 rows, has 2" in model and "ST-02 B: no way out" in model and "no R5" in model, model
    assert "TR-02 and TR-01: same state, event, guard and target" in model, model
    leaky, _ = parse("states[2]{id,name,type}:\n  ST-01,A,initial\n  ST-02,B,terminal\n"
                     "transitions[2]{id,from,event,guard,to,rule}:\n  TR-01,ST-01,go,,ST-02,R2\n  TR-02,ST-02,back,,ST-01,R3\n"
                     "cases[1]{id,tsi,covers,data,expected}:\n  TS_001,TSI-001,TR-01;TR-02,x,y\n")
    assert "terminal but TR-02" in "\n".join(analyse(leaky)["model"])
    clean, _ = parse("states[2]{id,name,type}:\n  ST-01,A,initial\n  ST-02,B,terminal\n"
                     "transitions[2]{id,from,event,guard,to,rule}:\n  TR-01,ST-01,go,,ST-02,R2\n  TR-02,ST-02,go,,ST-01,R5\n"
                     "cases[1]{id,tsi,covers,data,expected}:\n  TS_001,TSI-001,TR-01;TR-02,x ทดสอบ,status reads 'B'\n"
                     "questions[1]{id,ask,owner,status}:\n  Q1,why?,BA,open\n")
    out = analyse(clean)
    assert verdict(out) == 2, out
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "f.toon"
        p.write_text(SAMPLE, encoding="utf-8")
        assert "# Test design gaps:" in report(analyse(*parse(p.read_text(encoding="utf-8"))))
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
    ap.add_argument("model", nargs="?", type=Path)
    ap.add_argument("--out", type=Path, help="write the report here; stdout then gets the headline only")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.model:
        ap.error("model file required")
    out = analyse(*parse(inside_cwd(a.model).read_text(encoding="utf-8")))
    text = report(out)
    if a.out:
        inside_cwd(a.out).write_text(text, encoding="utf-8")
        print(text.splitlines()[0])
    else:
        print(text, end="")
    return verdict(out)


if __name__ == "__main__":
    sys.exit(main())
