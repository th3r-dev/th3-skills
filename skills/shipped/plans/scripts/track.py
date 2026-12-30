#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Track one plan inside the project: tasks for agents, one report for people. No GitHub needed.

  track.py init SLUG --title "<what>" --kind poc|large|change --screens none|same|new|rework
                [--goal "<done means>"] [--ticket ID] [--from POC-SLUG]
  track.py add SLUG "<task>" --check "<how done is checked>" [--after ID ...] [--covers FR-1 ...]
  track.py next SLUG                      # tasks that can start now
  track.py start SLUG ID [--by AGENT]
  track.py finish SLUG ID --proof "<what the check showed>"
  track.py block SLUG ID --why "<what is missing>"
  track.py drop SLUG ID --why "<reason>"
  track.py reopen SLUG ID --why "<reason>"
  track.py note SLUG "<decision or fact worth keeping>"
  track.py ticket SLUG ID                 # record a ticket opened after init
  track.py screens SLUG none|same|new|rework --why "<reason>"
  track.py render SLUG                    # rewrite the report after new test results
  track.py close SLUG [--no-tests "<why>"] [--no-design "<why>"]
  track.py list
  track.py --selftest

A plan lives in work/plans/SLUG/ under the project root (--root, default the git root, else the current
folder). track.json is the state; REPORT.md is written from it on every command, so never edit REPORT.md.

In a `large` plan the first task proves the riskiest idea: nothing else starts until it is done.
Test results come from the qa skill: qa/results.csv, and qa/verify.md written by verify_evidence.py.
`close` exits 1 while a task is open, a requirement in the spec has no task, a requirement a finished task
covers has no passing test, the results don't match TEST_PLAN.md (an unknown case, a case filed under another
requirement, a planned case with no result), or the tests are not verified PASS.

Screens: none (the work has no UI), same (a UI is used but looks as before), new, or rework (it looks different).
new and rework also need design/verify.md, written by the design skill's verify_design.py, to say PASS. A poc is
excused: its screens are throwaway, so a plan made --from it must draw them again, and closes only when
verify_design.py ran with --product: decisions, flow and brand are written down too.
One writer: only the main session runs the commands that change a plan; workers report back to it.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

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
    "flow.md": "Flow", "qa/verify.md": "Test evidence check", "design/verify.md": "Design check",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERDICT = re.compile(r"^# Evidence check: (\w+)", re.M)
CLOSED = {"done", "dropped"}
REQUIREMENT = re.compile(r"\b(?:N?FR|CR|KEEP)-\d+\b")
SPEC_ROW = re.compile(r"^\s*[-*|]\s*\**((?:N?FR|CR|KEEP)-\d+)\**\s*[:|]", re.M)
SCREENS = {"none": "None", "same": "Used, look unchanged", "new": "New", "rework": "Reworked"}
DESIGNED = {"new", "rework"}
AS_PRODUCT = "Checked as: a product"
DESIGN_VERDICT = re.compile(r"^# Design check: (\w+)", re.M)
DESIGN_FACTS = re.compile(r"^(Approved|Scored by): (.+)$", re.M)
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
NOT_A_CASE = {"setup", "teardown", "hygiene"}


class PlanError(Exception):
    pass


def project_root(given: str | None) -> Path:
    if given:
        return Path(given).resolve()
    with contextlib.suppress(OSError, subprocess.CalledProcessError):
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(top.stdout.strip()).resolve()
    return Path.cwd().resolve()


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
    plan["updated"] = now()
    replace_text(folder / "track.json", json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    replace_text(folder / "REPORT.md", report(folder, plan))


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


def results(folder: Path) -> list[dict]:
    path = folder / "qa" / "results.csv"
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v or "").strip() for k, v in row.items() if isinstance(v, (str, type(None))) and k} for row in csv.DictReader(handle)]


def test_verdict(folder: Path) -> str:
    rows, checked = folder / "qa" / "results.csv", folder / "qa" / "verify.md"
    if not rows.is_file():
        return "NOT RUN"
    if not checked.is_file():
        return "NOT CHECKED"
    if checked.stat().st_mtime < rows.stat().st_mtime:
        return "OUT OF DATE"
    found = VERDICT.search(checked.read_text(encoding="utf-8"))
    return found.group(1) if found else "NOT CHECKED"


def design_verdict(folder: Path) -> str:
    checked = folder / "design" / "verify.md"
    if not checked.is_file():
        return "NOT RUN"
    inputs = [p for name in ("*.toon", "*.csv") for p in checked.parent.glob(name)]
    if any(p.stat().st_mtime > checked.stat().st_mtime for p in inputs):
        return "OUT OF DATE"
    found = DESIGN_VERDICT.search(checked.read_text(encoding="utf-8"))
    return found.group(1) if found else "NOT RUN"


def needs_design(plan: dict) -> bool:
    return plan.get("screens") in DESIGNED and plan["kind"] != "poc"


def design_problems(folder: Path, plan: dict, skip: str | None) -> list[str]:
    screens = plan.get("screens")
    if screens not in SCREENS:
        return [f"no word on screens: run `screens {folder.name} none|same|new|rework --why ...`"]
    pictures = [r.get("step") for r in results(folder) if r.get("screenshot", "").lower().endswith(PICTURES)]
    if screens == "none" and pictures:
        return [f"the plan says it has no screens, but {pictures[0]} shows one: set same, new or rework"]
    if needs_design(plan) and not skip and (verdict := design_verdict(folder)) != "PASS":
        return [f"design is {verdict}: run the design skill and its verify_design.py, or give --no-design a reason"]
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
    if design_verdict(folder) != "PASS":
        lines.append(f"**Design check: {design_verdict(folder)}.**")
    if facts and not facts.get("Approved", "").startswith("user"):
        lines.append("**The user has not picked this design.** The agent chose it.")
    if facts and facts.get("Scored by") == "the author":
        lines.append("**The design was scored only by whoever built it.**")
    return lines


def untested(folder: Path, plan: dict) -> list[str]:
    passed = {r.get("claim") for r in results(folder) if r.get("status", "").upper() == "PASS"}
    wanted = {claim for t in plan["tasks"] if t["status"] == "done" for claim in t["covers"]}
    return sorted(wanted - passed)


def specified(folder: Path) -> set[str]:
    specs = [folder / "SRS.md", *folder.glob("CHANGE*.md")]
    return {found for path in specs if path.is_file() for found in SPEC_ROW.findall(path.read_text(encoding="utf-8"))}


def uncovered(folder: Path, plan: dict) -> list[str]:
    return sorted(specified(folder) - {claim for t in plan["tasks"] for claim in t["covers"]})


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


def grown(folder: Path) -> bool:
    return any(load(p.parent).get("from") == folder.name for p in folder.parent.glob("*/track.json"))


def design_picked(folder: Path) -> bool:
    system = folder.parents[2] / "design" / "system.toon"
    return system.is_file() and re.search(r"^approved: *\S", system.read_text(encoding="utf-8"), re.M) is not None


def design_next(folder: Path, plan: dict) -> str:
    slug = folder.name
    if plan["kind"] == "poc":
        if plan["closed"] and plan.get("screens") in DESIGNED and not grown(folder):
            return (f"DESIGN NEXT: {slug} works, but nobody designed its screens. Before anything else is built on it, run "
                    f"`init {slug}-product --title ... --kind large --from {slug} --screens new` and then the design skill")
        return ""
    if plan["closed"]:
        return "" if plan.get("screens") in SCREENS else f"DESIGN NEVER CHECKED: say so with `screens {slug} none|same|new|rework --why ...`"
    proven = plan["kind"] != "large" or (plan["tasks"] and plan["tasks"][0]["status"] == "done")
    if needs_design(plan) and proven and not design_picked(folder):
        return "DESIGN NEXT: no design/system.toon with an approved direction. Run the design skill before any task that draws a screen"
    return ""


def with_design(folder: Path, plan: dict, text: str) -> str:
    return "\n".join(line for line in (text, design_next(folder, plan)) if line)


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
    for warning in design_warnings(folder, plan):
        lines += [f"> {warning}", ""]
    facts = [["Kind", KINDS[plan["kind"]]], ["Done means", plan["goal"] or "Not written yet"],
             ["Screens", SCREENS.get(plan.get("screens"), "Not said yet")], ["Ticket", plan["ticket"] or "None, tracked here"], ["Started", plan["created"]], ["Updated", plan["updated"]]]
    if plan.get("from"):
        facts.insert(1, ["Built from", f"[{plan['from']}](../{plan['from']}/REPORT.md)"])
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


def check_origin(folder: Path, origin: str, screens: str) -> None:
    earlier = load(plan_dir(folder.parents[2], origin))
    if earlier["kind"] != "poc" or not earlier["closed"]:
        raise PlanError(f"{origin} is not a closed poc")
    if earlier.get("screens") in DESIGNED and screens in {"same", "rework"}:
        raise PlanError(f"the screens of {origin} were throwaway: use --screens new, and design them")


def cmd_init(folder: Path, args) -> str:
    if (folder / "track.json").exists():
        raise PlanError(f"{folder} already has a plan: continue it, or pick another slug")
    if args.origin:
        check_origin(folder, args.origin, args.screens)
    folder.mkdir(parents=True, exist_ok=True)
    plan = {"title": args.title, "kind": args.kind, "goal": args.goal, "ticket": args.ticket,
            "screens": args.screens, "from": args.origin,
            "created": now(), "updated": now(), "closed": "", "tasks": [], "log": []}
    save(folder, plan)
    return f"{folder / 'REPORT.md'}"


def cmd_add(folder: Path, args) -> str:
    plan = load(folder)
    if plan["kind"] == "poc" and plan["closed"] and plan.get("screens") in DESIGNED:
        raise PlanError(f"{folder.name} is a closed poc and its screens were throwaway: don't grow it into the product. "
                        f"Run `init {folder.name}-product --title ... --kind large --from {folder.name} --screens new`, then the design skill")
    for earlier in args.after:
        find(plan, earlier)
    task = {"id": len(plan["tasks"]) + 1, "title": args.task, "status": "todo", "check": args.check,
            "after": args.after, "covers": [c for given in args.covers for c in given.split(",") if c], "by": "", "note": ""}
    plan["tasks"].append(task)
    plan["closed"] = ""
    save(folder, plan)
    return f"T{task['id']}"


def cmd_move(folder: Path, args) -> str:
    plan = load(folder)
    task = find(plan, args.id)
    allowed, target = MOVES[args.command]
    if task["status"] not in allowed:
        raise PlanError(f"T{task['id']} is {STATUS_WORDS[task['status']].lower()}: cannot {args.command} it")
    if args.command == "start" and (waits := waiting_for(plan, task)):
        raise PlanError(f"T{task['id']} waits for " + ", ".join(f"T{i}" for i in waits))
    task["status"] = target
    if args.command == "start":
        task["by"], task["note"] = args.by, ""
    else:
        task["note"] = args.text
        log(plan, f"T{task['id']} {STATUS_WORDS[target].lower()}: {args.text}")
    if args.command == "reopen":
        plan["closed"] = ""
    save(folder, plan)
    return with_design(folder, plan, f"T{task['id']} {STATUS_WORDS[target].lower()}")


def cmd_next(folder: Path, args) -> str:
    plan = load(folder)
    tasks = "\n".join(f"T{t['id']} {t['title']} | done when: {t['check']}" for t in ready(plan)) or "nothing can start now"
    return with_design(folder, plan, tasks)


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
    plan["screens"], plan["closed"] = args.screens, ""
    log(plan, f"Screens: {SCREENS[args.screens].lower()}. {args.why}")
    save(folder, plan)
    return f"screens {args.screens}"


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
    if gaps := uncovered(folder, plan):
        problems.append("no task covers " + ", ".join(gaps))
    if problems:
        raise PlanError("not done\n" + "\n".join(f"  - {p}" for p in problems))
    if verdict != "PASS":
        log(plan, f"Closed without verified tests: {args.no_tests}")
    plan["no_design"] = (needs_design(plan) and args.no_design) or ""
    if plan["no_design"]:
        log(plan, f"Closed without a design check: {args.no_design}")
    plan["closed"] = now()
    save(folder, plan)
    return with_design(folder, plan, f"closed, report at {folder / 'REPORT.md'}")


def list_plans(root: Path) -> str:
    rows = []
    for path in sorted(plans_dir(root).glob("*/track.json")):
        plan = load(path.parent)
        rows.append(with_design(path.parent, plan, f"{path.parent.name}: {plan['title']} | {headline(path.parent, plan)}"))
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
    made.add_argument("--from", dest="origin", default="")
    made = command("screens", cmd_screens)
    made.add_argument("screens", choices=SCREENS)
    made.add_argument("--why", type=words, required=True)
    made = command("add", cmd_add)
    made.add_argument("task", type=words)
    made.add_argument("--check", type=words, required=True)
    made.add_argument("--after", type=task_number, nargs="+", default=[])
    made.add_argument("--covers", nargs="+", default=[])
    made = command("start", cmd_move)
    made.add_argument("id", type=task_number)
    made.add_argument("--by", default="")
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
        expect(0, "no plans yet", "list")
        expect(1, "not a slug", "init", "../out", "--title", "x", "--kind", "poc", "--screens", "none")
        expect(1, "run init first", "next", "shop")
        expect(0, "REPORT.md", "init", "shop", "--title", "Shop | orders", "--kind", "large", "--screens", "none")
        expect(1, "already has a plan", "init", "shop", "--title", "again", "--kind", "poc", "--screens", "none")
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
        (tests / "verify.md").write_text("# Evidence check: FAIL\n", encoding="utf-8")
        expect(1, "tests are FAIL", "close", "shop")
        expect(0, "3 of 3", "render", "shop")
        assert "1 of 2 passed." in page() and "Page is blank" in page() and "[a b.png](<qa/shots/a b.png>)" in page()
        (tests / "verify.md").write_text("# Evidence check: PASS\n", encoding="utf-8")
        os.utime(tests / "verify.md", (1, 1))
        expect(1, "tests are OUT OF DATE", "close", "shop")
        os.utime(tests / "verify.md")
        expect(1, "TS_001 shows one", "close", "shop")
        expect(2, "required: --screens", "init", "bare", "--title", "x", "--kind", "poc")
        expect(0, "screens same", "screens", "shop", "same", "--why", "it only fills them")
        assert "| Screens | Used, look unchanged |" in page() and "it only fills them" in page()
        expect(1, "no passing test for FR-2", "close", "shop")
        expect(0, "3 of 3", "render", "shop")
        assert "no passing test yet: FR-2." in page()
        (folder / "CHANGE-cart.md").write_text("# Change: cart", encoding="utf-8")
        rows = (tests / "results.csv").read_text(encoding="utf-8")
        (tests / "results.csv").write_text(rows + "TS_003,Export opens,FR-2,PASS,2 rows,2 rows,,,\n", encoding="utf-8")
        os.utime(tests / "verify.md")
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
        os.utime(tests / "verify.md")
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

        expect(0, "REPORT.md", "init", "tidy", "--title", "Tidy", "--kind", "large", "--screens", "none")
        expect(0, "T1", "add", "tidy", "Risk", "--check", "x")
        expect(0, "T2", "add", "tidy", "Rest", "--check", "x")
        expect(0, "dropped", "drop", "tidy", "1", "--why", "skipped")
        expect(0, "nothing can start", "next", "tidy")
        expect(1, "instead of proven", "close", "tidy", "--no-tests", "x")

        expect(0, "REPORT.md", "init", "fix", "--title", "แก้รายงาน", "--kind", "change", "--screens", "none")
        expect(0, "T1", "add", "fix", "Copy", "--check", "text shows")
        expect(0, "in progress", "start", "fix", "1")
        expect(0, "done", "finish", "fix", "1", "--proof", "shown")
        expect(0, "closed", "close", "fix", "--no-tests", "text only")
        report_text = (Path(tmp) / "work/plans/fix/REPORT.md").read_text(encoding="utf-8")
        assert "แก้รายงาน" in report_text and "Closed without verified tests: text only" in report_text
        def small(slug: str, *more: str) -> Path:
            expect(0, "REPORT.md", "init", slug, "--title", slug, *more)
            expect(0, "T1", "add", slug, "Page", "--check", "it shows")
            expect(0, "in progress", "start", slug, "1")
            expect(0, "done", "finish", slug, "1", "--proof", "shown")
            return Path(tmp) / "work" / "plans" / slug

        look = small("look", "--kind", "change", "--screens", "rework")
        expect(1, "design is NOT RUN", "close", "look", "--no-tests", "x")
        (look / "design").mkdir()
        verdict, bench = look / "design" / "verify.md", look / "design" / "glance.toon"
        verdict.write_text("# Design check: FAIL\n", encoding="utf-8")
        expect(1, "design is FAIL", "close", "look", "--no-tests", "x")
        verdict.write_text("# Design check: PASS\n\nApproved: assumed\n\nScored by: the author\n", encoding="utf-8")
        bench.write_text("x", encoding="utf-8")
        os.utime(verdict, (1, 1))
        expect(1, "design is OUT OF DATE", "close", "look", "--no-tests", "x")
        os.utime(verdict)
        expect(0, "closed", "close", "look", "--no-tests", "x")
        top = (look / "REPORT.md").read_text(encoding="utf-8").split("## Tasks")[0]
        assert "has not picked this design" in top and "only by whoever built it" in top and "| Screens | Reworked |" in top
        verdict.write_text("# Design check: PASS\n\nApproved: user 2026-12-30, A\n\nScored by: a fresh critic\n", encoding="utf-8")
        expect(0, "Closed", "render", "look")
        assert "> **" not in (look / "REPORT.md").read_text(encoding="utf-8")

        skipped = small("skipped", "--kind", "large", "--screens", "new")
        expect(0, "closed", "close", "skipped", "--no-tests", "x", "--no-design", "no browser here")
        assert "> **Design not checked:** no browser here" in (skipped / "REPORT.md").read_text(encoding="utf-8")

        old = small("old", "--kind", "change", "--screens", "none")
        state = json.loads((old / "track.json").read_text(encoding="utf-8"))
        del state["screens"], state["from"]
        (old / "track.json").write_text(json.dumps(state), encoding="utf-8")
        expect(1, "screens old none|same|new|rework", "close", "old", "--no-tests", "x")
        (old / "track.json").write_text(json.dumps({**state, "closed": "2026-12-29 10:00"}), encoding="utf-8")

        idea = small("idea", "--kind", "poc", "--screens", "new")
        product = ("init", "product", "--title", "Product", "--kind", "large", "--from", "idea", "--screens")
        expect(1, "not a closed poc", *product, "new")
        expect(0, "DESIGN NEXT: idea works", "close", "idea", "--no-tests", "x")
        expect(0, "init idea-product", "list")
        expect(0, "DESIGN NEVER CHECKED", "list")
        expect(1, "don't grow it into the product", "add", "idea", "Export", "--check", "a file")
        assert "> **Throwaway screens.**" in (idea / "REPORT.md").read_text(encoding="utf-8")
        assert "> **Next:** idea works" in (idea / "REPORT.md").read_text(encoding="utf-8")
        expect(1, "were throwaway", *product, "rework")
        expect(0, "REPORT.md", *product, "new")
        assert "idea works" not in call("list")[1]
        expect(0, "T1", "add", "product", "Prove it", "--check", "it runs")
        assert "DESIGN NEXT" not in call("next", "product")[1]
        call("start", "product", "T1")
        expect(0, "DESIGN NEXT: no design/system.toon", "finish", "product", "T1", "--proof", "ran")
        (Path(tmp) / "design").mkdir()
        (Path(tmp) / "design/system.toon").write_text("approved: user 2026-12-30, A\n", encoding="utf-8")
        assert "DESIGN NEXT" not in call("next", "product")[1]
        checked = Path(tmp) / "work/plans/product/design/verify.md"
        checked.parent.mkdir()
        checked.write_text("# Design check: PASS\n\nApproved: user 2026-12-30, A\n", encoding="utf-8")
        expect(1, "verify_design.py again with --product", "close", "product", "--no-tests", "x")
        checked.write_text("# Design check: PASS\n\nChecked as: a product\n", encoding="utf-8")
        expect(0, "closed", "close", "product", "--no-tests", "x")
        assert "[idea](../idea/REPORT.md)" in (Path(tmp) / "work/plans/product/REPORT.md").read_text(encoding="utf-8")
        (Path(tmp) / "work/plans/fix/track.json").write_text("{", encoding="utf-8")
        expect(1, "not valid JSON", "next", "fix")
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
