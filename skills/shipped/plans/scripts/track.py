#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Track one plan inside the project: tasks for agents, one report for people. No GitHub needed.

  track.py init SLUG --title "<what>" --kind poc|large|change --screens none|same|new|rework --system same|grows
                [--goal "<done means>"] [--ticket ID] [--from POC-SLUG | POC-PLAN-FOLDER]
  track.py add SLUG "<task>" --check "<how done is checked>" [--after ID ...] [--covers FR-1 ...] [--system same|grows]
  track.py next SLUG                      # tasks that can start now
  track.py start SLUG ID [--by AGENT] [--no-architecture "<why>"] [--no-design "<why>"]
  track.py finish SLUG ID --proof "<what the check showed>"
  track.py block SLUG ID --why "<what is missing>"
  track.py drop SLUG ID --why "<reason>"
  track.py reopen SLUG ID --why "<reason>"
  track.py note SLUG "<decision or fact worth keeping>"
  track.py ticket SLUG ID                 # record a ticket opened after init
  track.py screens SLUG none|same|new|rework --why "<reason>"
  track.py system SLUG same|grows --why "<what it adds>"
  track.py render SLUG                    # rewrite the report after new test results
  track.py close SLUG [--no-tests "<why>"] [--no-design "<why>"] [--no-architecture "<why>"]
  track.py list
  track.py --selftest

A plan lives in work/plans/SLUG/ under the project root (--root, default the git root, else the current
folder). track.json is the state; REPORT.md is written from it on every command, so never edit REPORT.md.

In a `large` plan the first task proves the riskiest idea: nothing else starts until it is done.
Test results come from the qa skill: qa/results.toon, else qa/results.csv, and qa/verify.md written by
verify_evidence.py. That check and the design check each end with a hash of every file they judged. Once one of those
files changes, the verdict reads OUT OF DATE. File times don't count, so a fresh clone gets the same answer.
`close` exits 1 while a task is open, a requirement in the spec has no task, a requirement a finished task
covers has no passing test, the results don't match TEST_PLAN.md (an unknown case, a case filed under another
requirement, a planned case with no result), or the tests are not verified PASS.

Screens: none (the work has no UI), same (a UI is used but looks as before), new, or rework (it looks different).
new and rework also need design/verify.md, written by the design skill's verify_design.py, to say PASS, and a rework
needs the old screens' bench in design/before/glance.toon. A poc is excused: its screens are throwaway, so a plan made --from it must draw them again, and closes only when
verify_design.py ran with --product: decisions, flow and brand are written down too.

System: grows when the plan adds a part, stored data, sign-in or roles, deployment or new sections; same when it
doesn't. A plan that grows, one opened --from a poc, and a large one with new screens need ARCHITECTURE.md to pass
check_architecture.py before the first build task and at close. In a large plan without --from, task 1 (the risk)
may start first. A new request added to a finished plan says --system on add. `system grows` on a finished plan or one
that said same, and `add --system grows`, mark ARCHITECTURE.md and the design check stale until each one changes.
Design comes before the first build task too: new or reworked screens need design/system.toon with an approved
direction, and new screens or sections (rework that grows) their design/flow.md in the plan. --no-architecture and
--no-design record why, and the report says so at the top.
One writer: only the main session runs the commands that change a plan; workers report back to it.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from check_architecture import DOC as ARCHITECTURE
from check_architecture import REQUIREMENT, SAMPLE, cautions, copy_checked, project_root, specified, state
from check_architecture import problems as architecture_problems

KINDS = {"poc": "Prove an idea", "large": "Large request, riskiest idea first", "change": "Change to a shipped feature"}
STATUS_WORDS = {"todo": "To do", "doing": "In progress", "blocked": "Blocked", "done": "Done", "dropped": "Dropped"}
MOVES = {
    "start": ({"todo", "blocked"}, "doing"),
    "finish": ({"doing"}, "done"),
    "block": ({"todo", "doing"}, "blocked"),
    "drop": ({"todo", "doing", "blocked"}, "dropped"),
    "reopen": ({"done", "dropped", "blocked"}, "todo"),
}
DOCUMENTS = {
    "SRS.md": "Requirements", "CHANGE.md": "Change spec", "TEST_PLAN.md": "Test plan", "gaps.md": "Test design gaps",
    "ARCHITECTURE.md": "Architecture", "design/flow.md": "User flow",
    "flow.md": "Flow", "qa/verify.md": "Test evidence check", "design/verify.md": "Design check",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERDICT = re.compile(r"^# Evidence check: (\w+)", re.M)
CLOSED = {"done", "dropped"}
SYSTEM = {"same": "Stays as it is", "grows": "Grows"}
SHORTEST = 200
SCREENS = {"none": "None", "same": "Used, look unchanged", "new": "New", "rework": "Reworked"}
DESIGNED = {"new", "rework"}
AS_PRODUCT = "Checked as: a product"
DESIGN_VERDICT = re.compile(r"^# Design check: (\w+)", re.M)
DESIGN_CHECK = "design/verify.md"
INPUTS = re.compile(r"^<!-- inputs (\{.*\}) -->$", re.M)
DESIGN_FACTS = re.compile(r"^(Approved|Scored by): (.+)$", re.M)
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
NOT_A_CASE = {"setup", "teardown", "hygiene"}
APPROVED = re.compile(r"user \d{4}-\d\d-\d\d\W+\w|assumed")


class PlanError(Exception):
    pass


def plans_dir(root: Path) -> Path:
    return root / "work" / "plans"


def plan_dir(root: Path, slug: str) -> Path:
    if not SLUG.fullmatch(slug):
        raise PlanError(f"'{slug}' is not a slug: use lowercase words joined by '-'")
    return plans_dir(root) / slug


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def load(folder: Path) -> dict:
    try:
        return json.loads((folder / "track.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PlanError(f"no plan at {folder}: run init first") from None
    except json.JSONDecodeError as err:
        raise PlanError(f"{folder / 'track.json'} is not valid JSON: {err}") from None


def replace_text(path: Path, text: str) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def save(folder: Path, plan: dict) -> None:
    if plan.get("from") and (poc := copy_checked(folder, folder.parents[2])):
        plan["copy_checked"] = poc
    plan["updated"] = now()
    page = report(folder, plan)
    replace_text(folder / "track.json", json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    replace_text(folder / "REPORT.md", page)


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16] if path.is_file() else ""


def born(folder: Path) -> tuple[str, float]:
    told = state(folder)
    return told.get("created", ""), told.get("born", 0)


def log(plan: dict, text: str) -> None:
    plan["log"].append({"at": now(), "text": text})


def find(plan: dict, task_id: int) -> dict:
    for task in plan["tasks"]:
        if task["id"] == task_id:
            return task
    raise PlanError(f"no task {task_id} in this plan")


def waiting_for(plan: dict, task: dict) -> list[int]:
    waits = [i for i in task["after"] if find(plan, i)["status"] not in CLOSED]
    first = plan["tasks"][0]
    if plan["kind"] == "large" and task is not first and first["status"] != "done":
        waits = sorted({first["id"], *waits})
    return waits


def ready(plan: dict) -> list[dict]:
    return [t for t in plan["tasks"] if t["status"] == "todo" and not waiting_for(plan, t)]


def results_file(folder: Path) -> Path | None:
    return next((p for p in (folder / "qa" / "results.toon", folder / "qa" / "results.csv") if p.is_file()), None)


def toon_rows(path: Path) -> list[dict]:
    rows, row = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        body = line.strip()
        if not body or re.fullmatch(r"\[\d+\]:", body):
            continue
        if body.startswith("- "):
            row, body = {}, body[2:]
            rows.append(row)
        if row is None or ":" not in body:
            continue
        key, _, value = body.partition(":")
        value = value.strip()
        try:
            row[key.strip()] = str(json.loads(value)).strip() if value.startswith('"') else value
        except ValueError:
            raise PlanError(f"{path}: cannot read {body[:60]!r}") from None
    return rows


def results(folder: Path) -> list[dict]:
    path = results_file(folder)
    if not path:
        return []
    if path.suffix == ".toon":
        return toon_rows(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v or "").strip() for k, v in row.items() if isinstance(v, (str, type(None))) and k} for row in csv.DictReader(handle)]


def judged_from(verdict: Path) -> dict | None:
    found = INPUTS.search(verdict.read_text(encoding="utf-8"))
    with contextlib.suppress(ValueError):
        return json.loads(found[1]).get("files") if found else None
    return None


def changed_since(verdict: Path, inputs: list[Path]) -> bool:
    files = judged_from(verdict)
    if files is None:
        return True
    here = verdict.parent
    return (any(p.relative_to(here).as_posix() not in files for p in inputs)
            or any(fingerprint(here / name) != mark for name, mark in files.items()))


def test_verdict(folder: Path) -> str:
    rows, checked = results_file(folder), folder / "qa" / "verify.md"
    if not rows:
        return "NOT RUN"
    if not checked.is_file():
        return "NOT CHECKED"
    if changed_since(checked, [rows]):
        return "OUT OF DATE"
    found = VERDICT.search(checked.read_text(encoding="utf-8"))
    return found.group(1) if found else "NOT CHECKED"


def design_verdict(folder: Path, stale: dict) -> str:
    checked = folder / DESIGN_CHECK
    if not checked.is_file():
        return "NOT RUN"
    inputs = [p for name in ("*.toon", "*.csv") for p in checked.parent.glob(name)]
    if stale.get(DESIGN_CHECK) == fingerprint(checked) or changed_since(checked, inputs):
        return "OUT OF DATE"
    found = DESIGN_VERDICT.search(checked.read_text(encoding="utf-8"))
    return found.group(1) if found else "NOT RUN"


def needs_design(plan: dict) -> bool:
    return plan.get("screens") in DESIGNED and plan["kind"] != "poc"


def benched(path: Path) -> bool:
    return path.is_file() and re.search(r"^views\[[1-9]", path.read_text(encoding="utf-8"), re.M) is not None


def design_problems(folder: Path, plan: dict, skip: str | None) -> list[str]:
    screens = plan.get("screens")
    if screens not in SCREENS:
        return [f"no word on screens: run `screens {folder.name} none|same|new|rework --why ...`"]
    pictures = [r.get("step") for r in results(folder) if r.get("screenshot", "").lower().endswith(PICTURES)]
    if screens == "none" and pictures:
        return [f"the plan says it has no screens, but {pictures[0]} shows one: set same, new or rework"]
    if needs_design(plan) and not skip and (verdict := design_verdict(folder, stale := plan.get("stale", {}))) != "PASS":
        todo = ("the plan grew, so bench it again with glance.py, score it under new critic names and run verify_design.py"
                if stale.get(DESIGN_CHECK) == fingerprint(folder / DESIGN_CHECK) else "run the design skill and its verify_design.py")
        return [f"design is {verdict}: {todo}, or give --no-design a reason"]
    if screens == "rework" and needs_design(plan) and not skip and not benched(folder / "design" / "before" / "glance.toon"):
        return ["a rework needs the old screens benched before the first edit, in design/before/glance.toon: run glance.py on the "
                "old version with --out design/before, or give --no-design a reason"]
    if needs_design(plan) and not skip and plan.get("from") and AS_PRODUCT not in (folder / "design" / "verify.md").read_text(encoding="utf-8"):
        return ["this plan turns a poc into a product: run verify_design.py again with --product"]
    return []


def design_warnings(folder: Path, plan: dict) -> list[str]:
    if plan.get("screens") not in DESIGNED:
        return []
    if plan["kind"] == "poc":
        return ["**Throwaway screens.** They were not designed. Draw them again before this becomes a product.",
                *([f"**Next:** {design_next(folder, plan).removeprefix('DESIGN NEXT: ')}."] if design_next(folder, plan) else [])]
    if plan.get("no_design"):
        return [f"**Design not checked:** {cell(plan['no_design'])}"]
    checked = folder / "design" / "verify.md"
    facts = dict(DESIGN_FACTS.findall(checked.read_text(encoding="utf-8"))) if checked.is_file() else {}
    lines = []
    if (verdict := design_verdict(folder, plan.get("stale", {}))) != "PASS":
        lines.append(f"**Design check: {verdict}.**")
    if facts and not facts.get("Approved", "").startswith("user"):
        lines.append("**The user has not picked this design.** The agent chose it.")
    if facts and facts.get("Scored by") == "the author":
        lines.append("**The design was scored only by whoever built it.**")
    return lines


def needs_architecture(plan: dict) -> bool:
    return bool(plan.get("from")) or plan.get("system") == "grows" or (plan["kind"] == "large" and plan.get("screens") == "new")


def risk_open(plan: dict) -> bool:
    return plan["kind"] == "large" and not plan.get("from") and not (plan["tasks"] and plan["tasks"][0]["status"] == "done")


def architecture_gaps(folder: Path, plan: dict, built: bool = False) -> list[str]:
    if not needs_architecture(plan):
        return []
    found = architecture_problems(folder, folder.parents[2], built)
    page = folder / ARCHITECTURE
    if page.is_file() and plan.get("stale", {}).get(ARCHITECTURE) == fingerprint(page):
        found.append(f"{ARCHITECTURE} is older than what this plan now adds: update it, then have it challenged and approved again")
    copied = [p.parent.name for p in folder.parent.glob(f"*/{ARCHITECTURE}")
              if page.is_file() and fingerprint(p) == fingerprint(page) and born(p.parent) < born(folder)]
    if copied:
        found.append(f"{ARCHITECTURE} is {copied[0]}'s, unchanged: add what this plan brings, then have it challenged and approved again")
    return found


def flow_missing(folder: Path, plan: dict) -> bool:
    screens = plan.get("screens")
    adds = screens == "new" or (screens == "rework" and plan.get("system") == "grows")
    flows = (folder / "design" / "flow.md", folder.parents[2] / "design" / "flow.md")
    return (adds and plan["kind"] != "poc"
            and not any(f.is_file() and len(f.read_text(encoding="utf-8").strip()) >= SHORTEST for f in flows))


def system_unsaid(folder: Path, plan: dict) -> list[str]:
    if plan.get("system") in SYSTEM:
        return []
    return [f"no word on whether the system grows: run `system {folder.name} same|grows --why ...`"]


def check_start(folder: Path, plan: dict, task: dict, args) -> None:
    if unsaid := system_unsaid(folder, plan):
        raise PlanError(unsaid[0])
    if risk_open(plan) and task is plan["tasks"][0]:
        return
    if gaps := architecture_gaps(folder, plan):
        if not args.no_architecture:
            raise PlanError("\n".join([
                f"T{task['id']} waits for the architecture, a plan document and not a task (software-engineer system-design):",
                *(f"  - {gap}" for gap in gaps), '  or start with --no-architecture "<why>"']))
        plan["no_architecture"] = args.no_architecture
        log(plan, f"T{task['id']} started without a passing architecture: {args.no_architecture}")
    if gaps := design_gaps(folder, plan):
        if not args.no_design:
            raise PlanError("\n".join([
                f"T{task['id']} waits for the design, a plan step and not a task (design core):",
                *(f"  - {gap}" for gap in gaps), '  or start with --no-design "<why>"']))
        plan["built_early"] = args.no_design
        log(plan, f"T{task['id']} started before its design: {args.no_design}")


def design_gaps(folder: Path, plan: dict) -> list[str]:
    gaps = []
    if needs_design(plan) and not design_picked(folder):
        gaps.append("no design/system.toon with an approved direction")
    if flow_missing(folder, plan):
        gaps.append(f"no user flow for the new screens in {folder / 'design' / 'flow.md'} or the project's design/flow.md")
    return gaps


def architecture_warnings(folder: Path, plan: dict) -> list[str]:
    lines = [f"**Architecture not checked:** {cell(plan['no_architecture'])}"] if plan.get("no_architecture") else []
    if plan.get("built_early"):
        lines.append(f"**Built before its design:** {cell(plan['built_early'])}")
    return [*lines, *cautions(folder, folder.parents[2], plan.get("copy_checked", ""))]


def architecture_next(folder: Path, plan: dict) -> str:
    if plan["closed"] or risk_open(plan) or not architecture_gaps(folder, plan):
        return ""
    return f"ARCHITECTURE NEXT: {folder.name} needs a passing {ARCHITECTURE} (software-engineer system-design) before it builds"


def untested(folder: Path, plan: dict) -> list[str]:
    passed = {r.get("claim") for r in results(folder) if r.get("status", "").upper() == "PASS"}
    wanted = {claim for t in plan["tasks"] if t["status"] == "done" for claim in t["covers"]}
    return sorted(wanted - passed)


def uncovered(folder: Path, plan: dict) -> list[str]:
    return sorted(specified(folder) - {claim for t in plan["tasks"] if t["status"] != "dropped" for claim in t["covers"]})


def planned_cases(folder: Path) -> dict[str, set[str]]:
    path = folder / "TEST_PLAN.md"
    cases: dict[str, set[str]] = {}
    columns = None
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        if not line.lstrip().startswith("|"):
            columns = None
            continue
        cells = [c.strip(" *`") for c in re.split(r"(?<!\\)\|", line.strip())[1:]]
        names = [c.lower() for c in cells]
        if "case" in names and "requirement" in names:
            columns = names.index("case"), names.index("requirement")
        elif columns and len(cells) > max(columns) and cells[columns[0]].strip("-: "):
            cases.setdefault(cells[columns[0]], set()).update(REQUIREMENT.findall(cells[columns[1]]))
    return cases


def off_plan(folder: Path, plan: dict) -> list[str]:
    rows = [r for r in results(folder) if r.get("kind", "").lower() not in NOT_A_CASE]
    if not rows:
        return []
    cases = planned_cases(folder)
    if not cases:
        return ["TEST_PLAN.md has no table with Case and Requirement columns"]
    problems, ran = [], set()
    for row in rows:
        step, claim = row.get("step", ""), row.get("claim", "")
        case = next((c for c in sorted(cases, key=len, reverse=True) if re.match(re.escape(c) + r"(?![A-Za-z0-9])", step)), None)
        if case is None:
            problems.append(f"result {step or '(no step)'} is not a case in TEST_PLAN.md")
            continue
        ran.add(case)
        if claim not in cases[case]:
            problems.append(f"{step} is filed under {claim or 'nothing'}, TEST_PLAN.md says {', '.join(sorted(cases[case])) or 'nothing'}")
    wanted = {claim for t in plan["tasks"] if t["status"] == "done" for claim in t["covers"]}
    problems += [f"{case} is planned but has no result" for case, claims in cases.items() if case not in ran and claims & wanted]
    return problems


def cell(text: object) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def table(head: list[str], rows: list[list[object]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(cell, r)) + " |" for r in rows)]


def grown(folder: Path, plan: dict) -> bool:
    return bool(plan.get("grown_into")) or any(load(p.parent).get("from") == folder.name for p in folder.parent.glob("*/track.json"))


def product_command(folder: Path, plan: dict) -> str:
    slug = folder.name
    screens = "new" if plan.get("screens") in DESIGNED else "<none|new>"
    return (f"in a new folder beside this one run `init {slug}-product --title ... --kind large "
            f"--from ../{folder.parents[2].name}/work/plans/{slug} --screens {screens} --system grows`")


def keeps_poc_closed(folder: Path, plan: dict) -> str:
    return (f"{folder.name} is a closed poc: its code is evidence, so don't grow it into the product. Another question is "
            f"another poc. To keep it, {product_command(folder, plan)}, then system design")


def design_picked(folder: Path) -> bool:
    system = folder.parents[2] / "design" / "system.toon"
    found = re.search(r"^approved: *(.*)$", system.read_text(encoding="utf-8"), re.M) if system.is_file() else None
    return bool(found and APPROVED.match(found[1]))


def design_next(folder: Path, plan: dict) -> str:
    slug = folder.name
    if plan["kind"] == "poc":
        if plan["closed"] and plan.get("screens") in DESIGNED and not grown(folder, plan):
            return (f"DESIGN NEXT: {slug} works, but nobody designed its screens and its code is throwaway. Don't build on it "
                    f"or copy it: {product_command(folder, plan)}, then system design, then the design skill")
        return ""
    if plan["closed"]:
        if plan.get("screens") in SCREENS or grown(folder, plan):
            return ""
        keep = "" if plan["kind"] == "change" else f"; to turn it into a product instead, leave it closed and {product_command(folder, plan)}"
        return f"DESIGN NEVER CHECKED: say so with `screens {slug} none|same|new|rework --why ...`{keep}"
    proven = plan["kind"] != "large" or (plan["tasks"] and plan["tasks"][0]["status"] == "done")
    if needs_design(plan) and proven and not design_picked(folder):
        return "DESIGN NEXT: no design/system.toon with an approved direction. Run the design skill before any task that draws a screen"
    return ""


def with_next(folder: Path, plan: dict, text: str) -> str:
    return "\n".join(line for line in (text, architecture_next(folder, plan), design_next(folder, plan)) if line)


def headline(folder: Path, plan: dict) -> str:
    if plan["closed"]:
        return f"Closed {plan['closed']}"
    counts = [t["status"] for t in plan["tasks"]]
    if not counts:
        return "Planning, no tasks yet"
    parts = [f"{sum(s in CLOSED for s in counts)} of {len(counts)} tasks closed"]
    parts += [f"{counts.count(s)} {STATUS_WORDS[s].lower()}" for s in ("doing", "blocked") if s in counts]
    return ", ".join(parts)


def task_note(plan: dict, task: dict) -> str:
    waits = waiting_for(plan, task) if task["status"] == "todo" else []
    return "Waits for " + ", ".join(f"T{i}" for i in waits) if waits else task["note"]


def test_lines(folder: Path, plan: dict) -> list[str]:
    rows = results(folder)
    lines = ["", "## Test results", "", f"Evidence check: **{test_verdict(folder)}**"]
    missing = untested(folder, plan)
    if missing:
        lines += ["", f"Finished work with no passing test yet: {', '.join(missing)}."]
    if not rows:
        return lines
    if mismatches := off_plan(folder, plan):
        lines += ["", "Results that don't match the test plan:", "", *(f"- {cell(m)}" for m in mismatches)]
    passed = sum(r.get("status", "").upper() == "PASS" for r in rows)
    evidence = [
        " ".join(f"[{Path(p.strip()).name}](<qa/{p.strip()}>)" for f in ("screenshot", "data") for p in r.get(f, "").split(";") if p.strip())
        for r in rows
    ]
    return [
        *lines, "", f"{passed} of {len(rows)} passed.", "",
        *table(["Test", "Requirement", "What it checks", "Result", "What was seen", "Evidence"],
               [[r.get("step"), r.get("claim"), r.get("title"), r.get("status"), r.get("said") or r.get("actual"), e] for r, e in zip(rows, evidence)]),
    ]


def report(folder: Path, plan: dict) -> str:
    lines = [f"# {cell(plan['title'])}", "", f"**{headline(folder, plan)}**", ""]
    for warning in [*design_warnings(folder, plan), *architecture_warnings(folder, plan)]:
        lines += [f"> {warning}", ""]
    facts = [["Kind", KINDS[plan["kind"]]], ["Done means", plan["goal"] or "Not written yet"],
             ["Screens", SCREENS.get(plan.get("screens"), "Not said yet")], ["System", SYSTEM.get(plan.get("system"), "Not said yet")],
             ["Ticket", plan["ticket"] or "None, tracked here"], ["Started", plan["created"]], ["Updated", plan["updated"]]]
    if plan.get("from"):
        source = origin_folder(folder, plan["from"])
        link = os.path.relpath(source / "REPORT.md", folder).replace(" ", "%20")
        facts.insert(1, ["Built from", f"[{source.name}]({link})"])
    lines += table(["", ""], facts)
    blocked = [t for t in plan["tasks"] if t["status"] == "blocked"]
    if blocked:
        lines += ["", "## Needs attention", "", *(f"- T{t['id']} {cell(t['title'])}: {cell(t['note'])}" for t in blocked)]
    if plan["tasks"]:
        lines += ["", "## Tasks", "", *table(
            ["Task", "What", "Status", "Covers", "Done when", "Result or reason", "By"],
            [[f"T{t['id']}", t["title"], STATUS_WORDS[t["status"]], ", ".join(t["covers"]), t["check"], task_note(plan, t), t["by"]] for t in plan["tasks"]])]
    lines += test_lines(folder, plan)
    found = [(name, label) for name, label in DOCUMENTS.items() if (folder / name).is_file()]
    found += [(p.name, f"Change spec, {p.stem.removeprefix('CHANGE-')}") for p in sorted(folder.glob("CHANGE-*.md"))]
    if found:
        lines += ["", "## Documents", "", *(f"- [{label}]({name})" for name, label in found)]
    if plan["log"]:
        lines += ["", "## Decisions and history", "", *(f"- {e['at']}: {cell(e['text'])}" for e in reversed(plan["log"]))]
    return "\n".join([*lines, "", "---", "", "Written by `track.py` from `track.json`. Edits here are overwritten.", ""])


def origin_folder(folder: Path, origin: str) -> Path:
    root = folder.parents[2]
    if "/" in origin or os.sep in origin:
        return (root / origin).resolve()
    return plan_dir(root, origin)


def check_origin(folder: Path, origin: str, screens: str) -> tuple[Path, dict]:
    source = origin_folder(folder, origin)
    earlier = load(source)
    if earlier["kind"] == "change" or not earlier["closed"]:
        raise PlanError(f"{origin} is not a closed poc or large plan")
    if earlier.get("screens") in DESIGNED and screens in {"same", "rework"}:
        raise PlanError(f"the screens of {origin} were throwaway: use --screens new, and design them")
    return source, earlier


def earlier_architecture(folder: Path) -> str:
    found = sorted((p for p in folder.parent.glob(f"*/{ARCHITECTURE}") if p.parent != folder and p.is_file()), key=lambda p: born(p.parent))
    if not found:
        return ""
    return (f"This project's architecture is {found[-1].relative_to(folder.parents[2]).as_posix()}: if this plan changes it, "
            "say --system grows, copy it into this plan and update it first")


def cmd_init(folder: Path, args) -> str:
    if (folder / "track.json").exists():
        raise PlanError(f"{folder} already has a plan: continue it, or pick another slug")
    source, earlier = check_origin(folder, args.origin, args.screens) if args.origin else (None, None)
    folder.mkdir(parents=True, exist_ok=True)
    plan = {"title": args.title, "kind": args.kind, "goal": args.goal, "ticket": args.ticket,
            "screens": args.screens, "system": args.system, "from": args.origin,
            "created": now(), "born": time.time(), "updated": now(), "closed": "", "tasks": [], "log": []}
    save(folder, plan)
    if source:
        earlier["grown_into"] = os.path.relpath(folder, source.parents[2])
        log(earlier, f"Product plan started: {earlier['grown_into']}")
        with contextlib.suppress(OSError):
            save(source, earlier)
    return with_next(folder, plan, "\n".join(filter(None, [str(folder / "REPORT.md"), earlier_architecture(folder)])))


def cmd_add(folder: Path, args) -> str:
    plan = load(folder)
    if plan["kind"] == "poc" and plan["closed"]:
        raise PlanError(keeps_poc_closed(folder, plan))
    if plan["closed"] and not args.system:
        raise PlanError(f"{folder.name} is finished: say whether this new request grows the system (a part, stored data, "
                        "sign-in or roles, deployment or sections): --system same|grows")
    extending = not args.system and plan["kind"] != "poc" and any(t["status"] == "done" for t in plan["tasks"])
    for earlier in args.after:
        find(plan, earlier)
    task = {"id": len(plan["tasks"]) + 1, "title": args.task, "status": "todo", "check": args.check,
            "after": args.after, "covers": [c for given in args.covers for c in given.split(",") if c], "by": "", "note": ""}
    plan["tasks"].append(task)
    plan["closed"] = ""
    if args.system == "grows" or (args.system and not plan.get("system")):
        record_system(folder, plan, args.system, args.task, outdates=args.system == "grows")
    save(folder, plan)
    reminder = (f"\nIf this adds a part, stored data, sign-in or roles, deployment or sections, record it before it starts: "
                f"`system {folder.name} grows --why \"<what>\"`") if extending else ""
    return with_next(folder, plan, f"T{task['id']}{reminder}")


def cmd_move(folder: Path, args) -> str:
    plan = load(folder)
    task = find(plan, args.id)
    allowed, target = MOVES[args.command]
    if task["status"] not in allowed:
        raise PlanError(f"T{task['id']} is {STATUS_WORDS[task['status']].lower()}: cannot {args.command} it")
    if args.command == "start":
        if waits := waiting_for(plan, task):
            raise PlanError(f"T{task['id']} waits for " + ", ".join(f"T{i}" for i in waits))
        check_start(folder, plan, task, args)
    task["status"] = target
    if args.command == "start":
        task["by"], task["note"] = args.by, ""
    else:
        task["note"] = args.text
        log(plan, f"T{task['id']} {STATUS_WORDS[target].lower()}: {args.text}")
    if args.command == "reopen":
        plan["closed"] = ""
    save(folder, plan)
    return with_next(folder, plan, f"T{task['id']} {STATUS_WORDS[target].lower()}")


def cmd_next(folder: Path, args) -> str:
    plan = load(folder)
    tasks = "\n".join(f"T{t['id']} {t['title']} | done when: {t['check']}" for t in ready(plan)) or "nothing can start now"
    return with_next(folder, plan, tasks)


def cmd_note(folder: Path, args) -> str:
    plan = load(folder)
    log(plan, args.text)
    save(folder, plan)
    return "noted"


def cmd_ticket(folder: Path, args) -> str:
    plan = load(folder)
    plan["ticket"] = args.ticket
    log(plan, f"Ticket {args.ticket}")
    save(folder, plan)
    return f"ticket {args.ticket}"


def cmd_screens(folder: Path, args) -> str:
    plan = load(folder)
    plan["screens"] = args.screens
    if not (plan["closed"] and plan["kind"] == "poc"):
        plan["closed"] = ""
    log(plan, f"Screens: {SCREENS[args.screens].lower()}. {args.why}")
    save(folder, plan)
    return f"screens {args.screens}"


def record_system(folder: Path, plan: dict, system: str, why: str, outdates: bool) -> None:
    plan["system"] = system
    if outdates:
        seen = {name: fingerprint(folder / name) for name in (ARCHITECTURE, DESIGN_CHECK)}
        plan.setdefault("stale", {}).update({name: mark for name, mark in seen.items() if mark})
    log(plan, f"System: {SYSTEM[system].lower()}. {why}")


def cmd_system(folder: Path, args) -> str:
    plan = load(folder)
    finished = bool(plan["closed"])
    closed_poc = finished and plan["kind"] == "poc"
    if closed_poc and args.system == "grows":
        raise PlanError(keeps_poc_closed(folder, plan))
    outdates = args.system == "grows" and (finished or plan.get("system") == "same")
    if not closed_poc:
        plan["closed"] = ""
    record_system(folder, plan, args.system, args.why, outdates)
    save(folder, plan)
    return with_next(folder, plan, f"system {args.system}")


def cmd_render(folder: Path, args) -> str:
    plan = load(folder)
    save(folder, plan)
    return headline(folder, plan)


def cmd_close(folder: Path, args) -> str:
    plan = load(folder)
    problems = [f"T{t['id']} is {STATUS_WORDS[t['status']].lower()}" for t in plan["tasks"] if t["status"] not in CLOSED]
    if not plan["tasks"]:
        problems.append("the plan has no tasks")
    elif plan["kind"] == "large" and plan["tasks"][0]["status"] == "dropped":
        problems.append("T1, the riskiest idea, was dropped instead of proven")
    verdict = test_verdict(folder)
    if verdict != "PASS" and not args.no_tests:
        problems.append(f"tests are {verdict}: run the qa evidence check, or give --no-tests a reason")
    if not args.no_tests and (missing := untested(folder, plan)):
        problems.append("no passing test for " + ", ".join(missing))
    if not args.no_tests:
        problems += off_plan(folder, plan)
    problems += design_problems(folder, plan, args.no_design)
    problems += system_unsaid(folder, plan)
    if not args.no_architecture and (gaps := architecture_gaps(folder, plan, built=True)):
        problems += [f"architecture: {gap}" for gap in gaps] + ["architecture: fix these, or give --no-architecture a reason"]
    if gaps := uncovered(folder, plan):
        problems.append("no task covers " + ", ".join(gaps))
    if problems:
        raise PlanError("not done\n" + "\n".join(f"  - {p}" for p in problems))
    if verdict != "PASS":
        log(plan, f"Closed without verified tests: {args.no_tests}")
    plan["no_design"] = (needs_design(plan) and args.no_design) or ""
    if plan["no_design"]:
        log(plan, f"Closed without a design check: {args.no_design}")
    plan["no_architecture"] = (needs_architecture(plan) and args.no_architecture) or ""
    if plan["no_architecture"]:
        log(plan, f"Closed without a passing architecture: {args.no_architecture}")
    plan["closed"] = now()
    save(folder, plan)
    return with_next(folder, plan, f"closed, report at {folder / 'REPORT.md'}")


def list_plans(root: Path) -> str:
    rows = []
    for path in sorted(plans_dir(root).glob("*/track.json")):
        plan = load(path.parent)
        rows.append(with_next(path.parent, plan, f"{path.parent.name}: {plan['title']} | {headline(path.parent, plan)}"))
    return "\n".join(rows) or "no plans yet"


def words(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError("must not be empty")
    return value.strip()


def task_number(value: str) -> int:
    match = re.fullmatch(r"[Tt]?(\d+)", value)
    if not match:
        raise argparse.ArgumentTypeError(f"'{value}' is not a task id such as T2")
    return int(match.group(1))


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="project root (default: the git root, else the current folder)")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="command")

    def command(name: str, run, slug: bool = True):
        made = sub.add_parser(name)
        made.set_defaults(run=run)
        if slug:
            made.add_argument("slug")
        return made

    made = command("init", cmd_init)
    made.add_argument("--title", type=words, required=True)
    made.add_argument("--kind", choices=KINDS, required=True)
    made.add_argument("--goal", default="")
    made.add_argument("--ticket", default="")
    made.add_argument("--screens", choices=SCREENS, required=True)
    made.add_argument("--system", choices=SYSTEM, required=True)
    made.add_argument("--from", dest="origin", default="")
    made = command("screens", cmd_screens)
    made.add_argument("screens", choices=SCREENS)
    made.add_argument("--why", type=words, required=True)
    made = command("system", cmd_system)
    made.add_argument("system", choices=SYSTEM)
    made.add_argument("--why", type=words, required=True)
    made = command("add", cmd_add)
    made.add_argument("task", type=words)
    made.add_argument("--check", type=words, required=True)
    made.add_argument("--after", type=task_number, nargs="+", default=[])
    made.add_argument("--covers", nargs="+", default=[])
    made.add_argument("--system", choices=SYSTEM)
    made = command("start", cmd_move)
    made.add_argument("id", type=task_number)
    made.add_argument("--by", default="")
    made.add_argument("--no-architecture", type=words)
    made.add_argument("--no-design", type=words)
    for name in ("finish", "block", "drop", "reopen"):
        made = command(name, cmd_move)
        made.add_argument("id", type=task_number)
        made.add_argument("--proof" if name == "finish" else "--why", dest="text", type=words, required=True)
    command("next", cmd_next)
    command("note", cmd_note).add_argument("text", type=words)
    command("ticket", cmd_ticket).add_argument("ticket", type=words)
    command("render", cmd_render)
    made = command("close", cmd_close)
    made.add_argument("--no-tests", type=words)
    made.add_argument("--no-design", type=words)
    made.add_argument("--no-architecture", type=words)
    command("list", None, slug=False)
    return ap


def run(argv: list[str]) -> int:
    ap = parser()
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.command:
        ap.error("a command is required")
    root = project_root(args.root)
    try:
        print(list_plans(root) if args.command == "list" else args.run(plan_dir(root, args.slug), args))
    except PlanError as err:
        print(err, file=sys.stderr)
        return 1
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        def call(*argv: str) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                try:
                    code = run(["--root", tmp, *argv])
                except SystemExit as stop:
                    code = int(stop.code or 0)
            return code, out.getvalue()

        def expect(code: int, text: str, *argv: str) -> None:
            got = call(*argv)
            assert got[0] == code and text in got[1], (argv, got)

        folder = Path(tmp) / "work" / "plans" / "shop"
        page = lambda: (folder / "REPORT.md").read_text(encoding="utf-8")

        def judge(verdict: Path, said: str) -> None:
            seen = {p.relative_to(verdict.parent).as_posix(): fingerprint(p) for name in ("*.toon", "*.csv") for p in verdict.parent.glob(name)}
            verdict.write_text(f"{said}\n<!-- inputs {json.dumps({'files': seen})} -->\n", encoding="utf-8")

        def checkout(*newest_first: Path) -> None:
            for age, path in enumerate(newest_first):
                os.utime(path, (3000 - age, 3000 - age))
        expect(0, "no plans yet", "list")
        expect(1, "not a slug", "init", "../out", "--title", "x", "--kind", "poc", "--screens", "none", "--system", "same")
        expect(1, "run init first", "next", "shop")
        expect(0, "REPORT.md", "init", "shop", "--title", "Shop | orders", "--kind", "large", "--screens", "none", "--system", "same")
        expect(1, "already has a plan", "init", "shop", "--title", "again", "--kind", "poc", "--screens", "none", "--system", "same")
        assert "# Shop \\| orders" in page() and "None, tracked here" in page() and "no tasks yet" in page()
        expect(1, "has no tasks", "close", "shop", "--no-tests", "x")
        expect(0, "T1", "add", "shop", "Prove two buyers cannot take one item", "--check", "race test passes", "--covers", "FR-1,")
        expect(0, "T2", "add", "shop", "Order page", "--check", "page lists orders")
        expect(0, "T3", "add", "shop", "Export", "--check", "file opens", "--after", "T2", "--covers", "FR-2")
        expect(1, "no task 9", "add", "shop", "Bad", "--check", "x", "--after", "9")
        expect(2, "must not be empty", "add", "shop", "No check", "--check", " ")
        assert call("next", "shop")[1].count("\n") == 1 and "Waits for T1" in page()
        expect(1, "waits for T1", "start", "shop", "2")
        expect(1, "cannot finish", "finish", "shop", "1", "--proof", "x")
        expect(0, "in progress", "start", "shop", "T1", "--by", "worker-a")
        expect(0, "blocked", "block", "shop", "1", "--why", "no database")
        assert "## Needs attention" in page() and "no database" in page()
        expect(0, "in progress", "start", "shop", "1")
        expect(0, "done", "finish", "shop", "1", "--proof", "500 races, one winner each")
        expect(0, "T2 Order page", "next", "shop")
        expect(1, "waits for T2", "start", "shop", "3")
        expect(0, "dropped", "drop", "shop", "2", "--why", "page exists")
        expect(0, "T3 Export", "next", "shop")
        expect(0, "in progress", "start", "shop", "3")
        expect(1, "T3 is in progress", "close", "shop")
        expect(0, "done", "finish", "shop", "3", "--proof", "opened in Excel")
        expect(1, "tests are NOT RUN", "close", "shop")

        tests = folder / "qa"
        tests.mkdir()
        (tests / "results.csv").write_text(
            "step,title,claim,status,expected,actual,said,screenshot,data\n"
            "TS_001,One winner,FR-1,PASS,one order,one order,,shots/a b.png,data/a.txt;data/b.txt\n"
            "TS_002,Loser told,FR-1,FAIL,sold out,blank page,Page is blank,,\n", encoding="utf-8")
        expect(1, "tests are NOT CHECKED", "close", "shop")
        judge(tests / "verify.md", "# Evidence check: FAIL")
        expect(1, "tests are FAIL", "close", "shop")
        state, rows = (folder / "track.json").read_bytes(), (tests / "results.csv").read_bytes()
        (tests / "results.csv").write_bytes(b"\xff")
        with contextlib.suppress(UnicodeDecodeError):
            call("add", "shop", "Again", "--check", "x")
        assert (folder / "track.json").read_bytes() == state, "a task was saved although the report failed"
        (tests / "results.csv").write_bytes(rows)
        expect(0, "3 of 3", "render", "shop")
        assert "1 of 2 passed." in page() and "Page is blank" in page() and "[a b.png](<qa/shots/a b.png>)" in page()
        (tests / "verify.md").write_text("# Evidence check: PASS\n", encoding="utf-8")
        expect(1, "tests are OUT OF DATE", "close", "shop")
        judge(tests / "verify.md", "# Evidence check: PASS")
        checkout(tests / "results.csv", tests / "verify.md")
        expect(1, "TS_001 shows one", "close", "shop")
        assert "OUT OF DATE" not in call("close", "shop")[1], "a checkout changed the test verdict"
        rows = (tests / "results.csv").read_bytes()
        (tests / "results.csv").write_bytes(rows.replace(b"blank page", b"a blank page"))
        os.utime(tests / "results.csv", (1, 1))
        expect(1, "tests are OUT OF DATE", "close", "shop")
        (tests / "results.csv").write_bytes(rows.replace(b"\n", b"\r\n"))
        assert "OUT OF DATE" not in call("close", "shop")[1], "a checkout changed the line ends"
        (tests / "results.csv").write_bytes(rows)
        (tests / "results.toon").write_text("[0]:\n", encoding="utf-8")
        expect(1, "tests are OUT OF DATE", "close", "shop")
        (tests / "results.toon").unlink()
        expect(2, "required: --screens", "init", "bare", "--title", "x", "--kind", "poc")
        expect(0, "screens same", "screens", "shop", "same", "--why", "it only fills them")
        assert "| Screens | Used, look unchanged |" in page() and "it only fills them" in page()
        expect(1, "no passing test for FR-2", "close", "shop")
        expect(0, "3 of 3", "render", "shop")
        assert "no passing test yet: FR-2." in page()
        (folder / "CHANGE-cart.md").write_text("# Change: cart", encoding="utf-8")
        rows = (tests / "results.csv").read_text(encoding="utf-8")
        (tests / "results.csv").write_text(rows + "TS_003,Export opens,FR-2,PASS,2 rows,2 rows,,,\n", encoding="utf-8")
        judge(tests / "verify.md", "# Evidence check: PASS")
        expect(1, "TEST_PLAN.md has no table", "close", "shop")
        plan_page = folder / "TEST_PLAN.md"
        head = "| Case | Requirement | Expected |\n|---|:---:|---|\n| TS_001 | FR-1 | a \\| b |\n| TS_002 | FR-1 | sold out |\n"
        plan_page.write_text(head + "| TS_003 | FR-1 | 2 rows |\n| TS_004 | FR-2 | empty |\n| TS_005 | FR-9 | later |\n", encoding="utf-8")
        expect(1, "TS_003 is filed under FR-2, TEST_PLAN.md says FR-1", "close", "shop")
        expect(1, "TS_004 is planned but has no result", "close", "shop")
        assert "TS_005" not in call("close", "shop")[1]
        expect(0, "3 of 3", "render", "shop")
        assert "- TS_004 is planned but has no result" in page()
        plan_page.write_text(head.replace("TS_002", "`TS_00`"), encoding="utf-8")
        expect(1, "result TS_002 is not a case", "close", "shop")
        plan_page.write_text(head + "\nMore\n\n| Requirement | Case |\n|---|---|\n| FR-1, FR-2 | TS_003 |\n", encoding="utf-8")
        rows = (tests / "results.csv").read_text(encoding="utf-8")
        (tests / "results.csv").write_text(rows + "TS_003-2,Export again,FR-1,PASS,2 rows,2 rows,,,\n", encoding="utf-8")
        judge(tests / "verify.md", "# Evidence check: PASS")
        (folder / "SRS.md").write_text("- FR-1: a\n- **FR-2**: b\n| NFR-1 | cost |\n- FR-7 came up in review\n", encoding="utf-8")
        expect(1, "no task covers NFR-1", "close", "shop")
        assert "FR-7" not in call("close", "shop")[1]
        (folder / "SRS.md").write_text("- FR-1: a\n- **FR-2**: b\n", encoding="utf-8")
        expect(0, "ticket 42", "ticket", "shop", "42")
        expect(0, "closed", "close", "shop")
        assert "[Change spec, cart](CHANGE-cart.md)" in page()
        assert "**Closed " in page() and "| Ticket | 42 |" in page() and "[Test evidence check](qa/verify.md)" in page()
        expect(0, "to do", "reopen", "shop", "3", "--why", "wrong column order")
        assert "2 of 3 tasks closed" in page() and "wrong column order" in page()
        expect(0, "shop: Shop", "list")

        expect(0, "REPORT.md", "init", "tidy", "--title", "Tidy", "--kind", "large", "--screens", "none", "--system", "same")
        expect(0, "T1", "add", "tidy", "Risk", "--check", "x")
        expect(0, "T2", "add", "tidy", "Rest", "--check", "x")
        expect(0, "dropped", "drop", "tidy", "1", "--why", "skipped")
        expect(0, "nothing can start", "next", "tidy")
        expect(1, "instead of proven", "close", "tidy", "--no-tests", "x")

        expect(0, "REPORT.md", "init", "cut", "--title", "Cut", "--kind", "change", "--screens", "none", "--system", "same")
        (Path(tmp) / "work/plans/cut/CHANGE.md").write_text("- CR-1: a\n", encoding="utf-8")
        expect(0, "T1", "add", "cut", "Do it", "--check", "x", "--covers", "CR-1")
        expect(0, "dropped", "drop", "cut", "1", "--why", "not now")
        expect(1, "no task covers CR-1", "close", "cut", "--no-tests", "x")

        expect(0, "REPORT.md", "init", "toon", "--title", "Toon", "--kind", "change", "--screens", "none", "--system", "same")
        qa = Path(tmp) / "work/plans/toon/qa"
        qa.mkdir()
        (qa / "results.csv").write_text("step,title,claim,status\nTS_001,Old,CR-1,FAIL\n", encoding="utf-8")
        (qa / "results.toon").write_text('[1]:\n  - step: TS_001\n    title: "New: from toon"\n    claim: CR-1\n    status: PASS\n', encoding="utf-8")
        expect(0, "no tasks yet", "render", "toon")
        toon_page = (qa.parent / "REPORT.md").read_text(encoding="utf-8")
        assert "1 of 1 passed." in toon_page and "New: from toon" in toon_page, toon_page
        (qa / "results.toon").write_text('[1]:\n  - step: "TS_001\n', encoding="utf-8")
        expect(1, "results.toon: cannot read", "render", "toon")

        expect(0, "REPORT.md", "init", "fix", "--title", "แก้รายงาน", "--kind", "change", "--screens", "none", "--system", "same")
        expect(0, "T1", "add", "fix", "Copy", "--check", "text shows")
        expect(0, "in progress", "start", "fix", "1")
        expect(0, "done", "finish", "fix", "1", "--proof", "shown")
        expect(0, "closed", "close", "fix", "--no-tests", "text only")
        report_text = (Path(tmp) / "work/plans/fix/REPORT.md").read_text(encoding="utf-8")
        assert "แก้รายงาน" in report_text and "Closed without verified tests: text only" in report_text
        def small(slug: str, *more: str) -> Path:
            expect(0, "REPORT.md", "init", slug, "--title", slug, "--system", "same", *more)
            expect(0, "T1", "add", slug, "Page", "--check", "it shows")
            expect(0, "in progress", "start", slug, "1")
            expect(0, "done", "finish", slug, "1", "--proof", "shown")
            return Path(tmp) / "work" / "plans" / slug

        system = Path(tmp) / "design" / "system.toon"
        system.parent.mkdir()
        approve = lambda: system.write_text("approved: user 2026-12-30, A\n", encoding="utf-8")
        approve()
        look = small("look", "--kind", "change", "--screens", "rework")
        expect(1, "design is NOT RUN", "close", "look", "--no-tests", "x")
        (look / "design").mkdir()
        verdict, bench = look / "design" / "verify.md", look / "design" / "glance.toon"
        judge(verdict, "# Design check: FAIL")
        expect(1, "design is FAIL", "close", "look", "--no-tests", "x")
        bench.write_text("x", encoding="utf-8")
        verdict.write_text("# Design check: PASS\n", encoding="utf-8")
        expect(1, "design is OUT OF DATE", "close", "look", "--no-tests", "x")
        judge(verdict, "# Design check: PASS\n\nApproved: assumed\n\nScored by: the author")
        bench.write_text("y", encoding="utf-8")
        os.utime(bench, (1, 1))
        expect(1, "design is OUT OF DATE", "close", "look", "--no-tests", "x")
        bench.write_text("x", encoding="utf-8")
        checkout(bench, verdict)
        expect(1, "design/before/glance.toon", "close", "look", "--no-tests", "x")
        (look / "design/before").mkdir()
        (look / "design/before/glance.toon").write_text("views[0]{view,width}:\n", encoding="utf-8")
        expect(1, "design/before/glance.toon", "close", "look", "--no-tests", "x")
        (look / "design/before/glance.toon").write_text("views[1]{view,width}:\n  /a,390\n", encoding="utf-8")
        expect(0, "closed", "close", "look", "--no-tests", "x")
        top = (look / "REPORT.md").read_text(encoding="utf-8").split("## Tasks")[0]
        assert "has not picked this design" in top and "only by whoever built it" in top and "| Screens | Reworked |" in top
        judge(verdict, "# Design check: PASS\n\nApproved: user 2026-12-30, A\n\nScored by: a fresh critic")
        expect(0, "Closed", "render", "look")
        assert "> **" not in (look / "REPORT.md").read_text(encoding="utf-8")

        skipped = small("skipped", "--kind", "large", "--screens", "new")
        expect(1, "architecture: no ARCHITECTURE.md", "close", "skipped", "--no-tests", "x", "--no-design", "no browser here")
        expect(0, "closed", "close", "skipped", "--no-tests", "x", "--no-design", "no browser here", "--no-architecture", "spike only")
        said = (skipped / "REPORT.md").read_text(encoding="utf-8")
        assert "> **Design not checked:** no browser here" in said and "> **Architecture not checked:** spike only" in said

        old = small("old", "--kind", "change", "--screens", "none")
        state = json.loads((old / "track.json").read_text(encoding="utf-8"))
        del state["screens"], state["from"], state["system"]
        (old / "track.json").write_text(json.dumps(state), encoding="utf-8")
        expect(1, "screens old none|same|new|rework", "close", "old", "--no-tests", "x")
        expect(1, "system old same|grows", "close", "old", "--no-tests", "x")
        expect(0, "T2", "add", "old", "Six new sections", "--check", "they show")
        expect(1, "system old same|grows", "start", "old", "2")
        (old / "track.json").write_text(json.dumps({**state, "closed": "2026-12-29 10:00"}), encoding="utf-8")

        legacy = small("legacy", "--kind", "large", "--screens", "none")
        state = json.loads((legacy / "track.json").read_text(encoding="utf-8"))
        del state["screens"]
        (legacy / "track.json").write_text(json.dumps({**state, "closed": "2026-12-29 10:00"}), encoding="utf-8")
        expect(0, "leave it closed and in a new folder", "next", "legacy")
        expect(0, "REPORT.md", "init", "kept", "--title", "Kept", "--kind", "large", "--screens", "new", "--system", "grows", "--from", "legacy")
        assert "screens legacy" not in call("list")[1]

        idea = small("idea", "--kind", "poc", "--screens", "new")
        product = ("init", "product", "--title", "Product", "--kind", "large", "--system", "grows", "--from", "idea", "--screens")
        expect(1, "not a closed poc", *product, "new")
        expect(0, "DESIGN NEXT: idea works", "close", "idea", "--no-tests", "x")
        expect(0, "init idea-product", "list")
        expect(0, "DESIGN NEVER CHECKED", "list")
        expect(1, "don't grow it into the product", "add", "idea", "Export", "--check", "a file")
        assert "> **Throwaway screens.**" in (idea / "REPORT.md").read_text(encoding="utf-8")
        assert "> **Next:** idea works" in (idea / "REPORT.md").read_text(encoding="utf-8")
        expect(1, "were throwaway", *product, "rework")
        expect(0, "ARCHITECTURE NEXT: product", *product, "new")
        assert "idea works" not in call("list")[1]
        expect(0, "T1", "add", "product", "Prove it", "--check", "it runs", "--covers", "FR-1", "FR-2")
        assert "DESIGN NEXT" not in call("next", "product")[1]
        made = Path(tmp) / "work" / "plans" / "product"
        expect(1, "T1 waits for the architecture", "start", "product", "T1")
        for folder in (Path(tmp) / "poc", Path(tmp) / "app", made / "design"):
            folder.mkdir(parents=True)
        (made / "SRS.md").write_text("- FR-1: a\n- FR-2: b\n", encoding="utf-8")
        (made / "ARCHITECTURE.md").write_text(SAMPLE.format(poc="poc", product="app"), encoding="utf-8")
        expect(1, "no user flow for the new screens", "start", "product", "T1")
        (made / "design/flow.md").write_text("word " * SHORTEST, encoding="utf-8")
        system.unlink()
        expect(1, "no design/system.toon with an approved direction", "start", "product", "T1")
        for said in ("pending", "not yet", "user, tomorrow"):
            system.write_text(f"approved: {said}\n", encoding="utf-8")
            expect(1, "no design/system.toon with an approved direction", "start", "product", "T1")
        for name in ("poc/cart.js", "app/shop.js"):
            (Path(tmp) / name).write_text("".join(f"export const {name[:3]}{n} = {n} * price;\n" for n in range(20)), encoding="utf-8")
        approve()
        expect(0, "in progress", "start", "product", "T1")
        assert "[Architecture](ARCHITECTURE.md)" in (made / "REPORT.md").read_text(encoding="utf-8")
        (Path(tmp) / "poc/cart.js").unlink()
        (Path(tmp) / "poc").rmdir()
        system.unlink()
        expect(0, "DESIGN NEXT: no design/system.toon", "finish", "product", "T1", "--proof", "ran")
        approve()
        assert "DESIGN NEXT" not in call("next", "product")[1]
        checked = Path(tmp) / "work/plans/product/design/verify.md"
        checked.parent.mkdir(exist_ok=True)
        judge(checked, "# Design check: PASS\n\nApproved: user 2026-12-30, A")
        expect(1, "verify_design.py again with --product", "close", "product", "--no-tests", "x")
        judge(checked, "# Design check: PASS\n\nChecked as: a product")
        expect(0, "closed", "close", "product", "--no-tests", "x")
        assert "[idea](../idea/REPORT.md)" in (made / "REPORT.md").read_text(encoding="utf-8")
        assert "> **The PoC folder is not here.**" in (made / "REPORT.md").read_text(encoding="utf-8")
        expect(1, "say whether this new request grows the system", "add", "product", "Sign-in", "--check", "it asks")
        expect(0, "ARCHITECTURE NEXT: product", "add", "product", "Sign-in", "--check", "it asks", "--system", "grows")
        expect(0, "record it before it starts", "add", "product", "Export", "--check", "a file")
        rebuild = ("--title", "x", "--kind", "large", "--screens", "new", "--system", "grows", "--from")
        expect(1, "not a closed poc or large plan", "init", "refused", *rebuild, "look")
        expect(0, "ARCHITECTURE NEXT: rebuilt", "init", "rebuilt", *rebuild, "skipped")

        def plan(slug: str, *more: str) -> Path:
            expect(0, "REPORT.md", "init", slug, "--title", slug, *more)
            expect(0, "T1", "add", slug, "Build", "--check", "it runs")
            return Path(tmp) / "work" / "plans" / slug

        def document(folder: Path, spec: str = "CHANGE.md") -> None:
            (folder / spec).write_text("- CR-1: a\n", encoding="utf-8")
            doc = SAMPLE.format(poc="none", product=".").replace("FR-1, FR-2", "CR-1")
            (folder / "ARCHITECTURE.md").write_text(doc.replace("Architecture: shop", folder.name), encoding="utf-8")

        grow = plan("grow", "--kind", "change", "--screens", "none", "--system", "grows")
        expect(1, "T1 waits for the architecture", "start", "grow", "1")
        assert "This project's architecture is work/plans/product/ARCHITECTURE.md" in call(
            "init", "later", "--title", "x", "--kind", "change", "--screens", "none", "--system", "same")[1]
        def update(page: Path) -> None:
            page.write_text(page.read_text(encoding="utf-8") + "\nUpdated.\n", encoding="utf-8")

        document(grow)
        expect(0, "in progress", "start", "grow", "1")
        expect(0, "blocked", "block", "grow", "1", "--why", "a second subsystem turned up")
        expect(0, "system grows", "system", "grow", "grows", "--why", "said again while it runs")
        expect(0, "in progress", "start", "grow", "1")
        expect(0, "done", "finish", "grow", "1", "--proof", "ran")
        expect(0, "T2", "add", "grow", "Cover", "--check", "x", "--covers", "CR-1")
        expect(0, "in progress", "start", "grow", "2")
        expect(0, "done", "finish", "grow", "2", "--proof", "ran")
        expect(0, "closed", "close", "grow", "--no-tests", "x")
        expect(0, "ARCHITECTURE NEXT: grow", "system", "grow", "grows", "--why", "a queue, after it was finished")
        os.utime(grow / "ARCHITECTURE.md")
        expect(0, "T3", "add", "grow", "Queue", "--check", "x")
        expect(1, "older than what this plan now adds", "start", "grow", "3")
        update(grow / "ARCHITECTURE.md")
        expect(0, "in progress", "start", "grow", "3")

        said = plan("said", "--kind", "change", "--screens", "none", "--system", "same")
        state = json.loads((said / "track.json").read_text(encoding="utf-8"))
        del state["system"]
        (said / "track.json").write_text(json.dumps(state), encoding="utf-8")
        document(said)
        expect(0, "system grows", "system", "said", "grows", "--why", "first time, while it runs")
        expect(0, "in progress", "start", "said", "1")

        more = plan("more", "--kind", "change", "--screens", "none", "--system", "same")
        document(more)
        expect(0, "T2", "add", "more", "Sign-in", "--check", "x", "--system", "grows")
        expect(1, "older than what this plan now adds", "start", "more", "2")

        again = plan("again", "--kind", "change", "--screens", "none", "--system", "grows")
        (again / "CHANGE.md").write_text("- CR-1: another\n", encoding="utf-8")
        (again / "ARCHITECTURE.md").write_bytes((grow / "ARCHITECTURE.md").read_bytes())
        expect(1, "is grow's, unchanged", "start", "again", "1")
        assert "ARCHITECTURE NEXT: grow" not in call("list")[1], "the original was blamed for its copy"
        document(again)
        expect(0, "in progress", "start", "again", "1")
        os.utime(made / "ARCHITECTURE.md")
        assert "architecture is work/plans/again/ARCHITECTURE.md" in call(
            "init", "latest", "--title", "x", "--kind", "change", "--screens", "none", "--system", "same")[1]

        rooted = plan("rooted", "--kind", "change", "--screens", "new", "--system", "same")
        expect(1, "no user flow for the new screens", "start", "rooted", "1")
        (Path(tmp) / "design/flow.md").write_text("word " * SHORTEST, encoding="utf-8")
        expect(0, "in progress", "start", "rooted", "1")
        (Path(tmp) / "design/flow.md").unlink()

        bare = plan("bare", "--kind", "change", "--screens", "none", "--system", "same")
        document(bare)
        expect(0, "ARCHITECTURE NEXT: bare", "system", "bare", "grows", "--why", "it stores bills now")
        expect(1, "older than what this plan now adds", "start", "bare", "1")
        (bare / "ARCHITECTURE.md").unlink()
        expect(1, "waits for the architecture", "start", "bare", "1")
        expect(0, "in progress", "start", "bare", "1", "--no-architecture", "the user said skip it")
        assert "> **Architecture not checked:** the user said skip it" in (bare / "REPORT.md").read_text(encoding="utf-8")

        big = plan("big", "--kind", "large", "--screens", "new", "--system", "grows")
        expect(0, "T2", "add", "big", "Rest", "--check", "x")
        expect(0, "in progress", "start", "big", "1")
        assert "ARCHITECTURE NEXT" not in call("next", "big")[1]
        expect(0, "ARCHITECTURE NEXT: big", "finish", "big", "1", "--proof", "risk holds")
        expect(1, "T2 waits for the architecture", "start", "big", "2")
        document(big, "CHANGE-shop.md")
        expect(1, "no user flow for the new screens", "start", "big", "2")
        expect(0, "in progress", "start", "big", "2", "--no-design", "no browser here")
        assert "> **Built before its design:** no browser here" in (big / "REPORT.md").read_text(encoding="utf-8")

        look = plan("sections", "--kind", "change", "--screens", "rework", "--system", "same")
        document(look)
        (look / "design").mkdir()
        judge(look / "design/verify.md", "# Design check: PASS")
        expect(0, "system grows", "system", "sections", "grows", "--why", "six sections")
        update(look / "ARCHITECTURE.md")
        expect(1, "no user flow for the new screens", "start", "sections", "1")
        (look / "design/flow.md").write_text("word " * SHORTEST, encoding="utf-8")
        expect(0, "in progress", "start", "sections", "1")
        expect(1, "design is OUT OF DATE: the plan grew, so bench it again", "close", "sections", "--no-tests", "x")

        spike = plan("spike", "--kind", "poc", "--screens", "none", "--system", "same")
        expect(0, "in progress", "start", "spike", "1")
        expect(0, "done", "finish", "spike", "1", "--proof", "ran")
        expect(0, "closed", "close", "spike", "--no-tests", "x")
        expect(1, "don't grow it into the product", "add", "spike", "More", "--check", "x")
        expect(0, "system same", "system", "spike", "same", "--why", "nothing in it is kept")
        assert "**Closed " in (spike / "REPORT.md").read_text(encoding="utf-8")
        expect(0, "screens same", "screens", "spike", "same", "--why", "one form")
        assert "**Closed " in (spike / "REPORT.md").read_text(encoding="utf-8"), "screens reopened a closed poc"
        expect(1, "don't grow it into the product", "system", "spike", "grows", "--why", "keep it")

        with tempfile.TemporaryDirectory() as beside:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = run(["--root", beside, "init", "real", "--title", "Real", "--kind", "large", "--screens", "none",
                            "--system", "grows", "--from", os.path.relpath(spike, Path(beside).resolve())])
            assert code == 0 and "ARCHITECTURE NEXT: real" in out.getvalue(), out.getvalue()
            assert "[spike](" in (Path(beside) / "work/plans/real/REPORT.md").read_text(encoding="utf-8")
        assert "Product plan started" in (spike / "REPORT.md").read_text(encoding="utf-8")
        (Path(tmp) / "work/plans/fix/track.json").write_text("{", encoding="utf-8")
        expect(1, "not valid JSON", "next", "fix")
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
