#!/usr/bin/env python3
"""Count the agentic-build gates that can be counted, and fail on a violation.

The flow's rules are prose, and prose is advisory: a ten-day agentic build kept all of them in
its CLAUDE.md and still reached round ten of one geometry check, built later-milestone features
while milestone 1 was unplayed, and opened 708 issues. This script counts the four gates that a
machine can count, so the loop stops instead of being reminded.

Input is a GitHub board as JSON (a list of issues):

    gh issue list --state all --limit 1000 --json number,title,state,milestone > board.json
    build_gates.py --from board.json --played M1 --max-open 20

--from is read relative to the folder the script runs in, and a path outside it is refused.

Without --from it reads stdin. Exits 1 when any gate is violated. stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict

# "round 4", "Round 10", "round10"
ROUND = re.compile(r"\bround\s*(\d{1,3})\b", re.I)
# "PR 791 r9", "PR 791 r10"
PR_ROUND = re.compile(r"\bPR\s*\d+\s*r(\d{1,3})\b", re.I)
# "#791", "(found in #865)"
CITATION = re.compile(r"#(\d{1,6})\b")
# the first integer in a milestone title: "M2 the full mountain" -> 2, "Phase 3" -> 3
MILESTONE_N = re.compile(r"(\d{1,3})")

MAX_ROUNDS = 3


def inside_work(p: str, what: str = "path") -> str:
    """CLI paths come from an agent, so this script only reads inside the folder it runs from."""
    root = os.path.realpath(os.getcwd())
    full = os.path.realpath(os.path.join(root, os.path.expanduser(p)))
    if full != root and not full.startswith(root + os.sep):
        raise ValueError(
            f"{what} {p!r} is outside the working folder {root}; run the script from that folder"
        )
    return full


def _text(issue: dict) -> str:
    return f"{issue.get('title') or ''}\n{issue.get('body') or ''}"


def _milestone_title(issue: dict) -> str:
    ms = issue.get("milestone")
    if isinstance(ms, dict):
        return ms.get("title") or ""
    return ms or ""


def milestone_number(title: str) -> int | None:
    m = MILESTONE_N.search(title or "")
    return int(m.group(1)) if m else None


def check_rounds(issues: list[dict], max_rounds: int = MAX_ROUNDS) -> list[str]:
    """A fix round past the third, and any one issue that spawned that many follow-ups."""
    out: list[str] = []
    for issue in issues:
        text = _text(issue)
        highest = 0
        for pattern in (ROUND, PR_ROUND):
            for raw in pattern.findall(text):
                highest = max(highest, int(raw))
        if highest > max_rounds:
            out.append(
                f"rounds: #{issue.get('number')} is round {highest} of one problem "
                f"(limit {max_rounds}) - {(issue.get('title') or '')[:70]}"
            )
    return out


def check_citations(
    issues: list[dict],
    max_citations: int = MAX_ROUNDS,
    ignore: set[int] | None = None,
) -> list[str]:
    """One issue cited by that many others is the same problem coming back.

    A tracking issue or epic is cited many times for a good reason - the brief's vision issue,
    a milestone umbrella. Pass those to --ignore rather than raising the threshold, so a real
    regress with four follow-ups still shows.
    """
    ignore = ignore or set()
    cited: dict[str, set[int]] = defaultdict(set)
    own = {str(i.get("number")) for i in issues}
    for issue in issues:
        number = issue.get("number")
        for target in set(CITATION.findall(_text(issue))):
            if target in own and target != str(number) and int(target) not in ignore:
                cited[target].add(number)
    out = []
    for target, sources in sorted(cited.items(), key=lambda kv: -len(kv[1])):
        if len(sources) >= max_citations:
            followups = ", ".join(f"#{n}" for n in sorted(sources))
            out.append(
                f"rounds: #{target} has {len(sources)} follow-up issues ({followups}) - "
                f"change the approach instead of another round"
            )
    return out


def check_ceiling(issues: list[dict], max_open: int) -> list[str]:
    open_issues = [i for i in issues if (i.get("state") or "").upper() == "OPEN"]
    if max_open and len(open_issues) > max_open:
        return [
            f"ceiling: {len(open_issues)} open issues, limit {max_open} - "
            f"close before opening; a new idea waits"
        ]
    return []


def check_milestone(issues: list[dict], played: str | None) -> list[str]:
    if not played:
        return ["milestone: --played not given - no record that the owner played a milestone"]
    played_n = milestone_number(played)
    if played_n is None:
        return [f"milestone: cannot read a number out of --played {played!r}"]
    out = []
    for issue in issues:
        if (issue.get("state") or "").upper() != "OPEN":
            continue
        title = _milestone_title(issue)
        n = milestone_number(title)
        if n is not None and n > played_n + 1:
            out.append(
                f"milestone: #{issue.get('number')} is in {title!r} but the owner has only "
                f"played {played!r} - finish and play {played_n + 1} first"
            )
    return out


def run(
    issues: list[dict],
    played: str | None,
    max_open: int,
    ignore: set[int] | None = None,
) -> list[str]:
    return (
        check_rounds(issues)
        + check_citations(issues, ignore=ignore)
        + check_ceiling(issues, max_open)
        + check_milestone(issues, played)
    )


SLICE = {"title": "M1 slice"}
TOWN = {"title": "M3 town"}

FIXTURE = [
    {"number": 1, "title": "Route floats", "state": "CLOSED", "milestone": SLICE},
    {"number": 2, "title": "Route still floats after round 4 (#1)", "state": "OPEN",
     "milestone": SLICE},
    {"number": 3, "title": "Grounding round 6: 19 parts still float", "state": "OPEN",
     "milestone": SLICE},
    {"number": 4, "title": "PR 791 r10: flags still float", "state": "OPEN", "milestone": SLICE},
    {"number": 5, "title": "Floats again (found in #1)", "state": "OPEN", "milestone": SLICE},
    {"number": 6, "title": "Another pass on #1", "state": "OPEN", "milestone": SLICE},
    {"number": 7, "title": "Pet skill trees", "state": "OPEN", "milestone": TOWN},
]


def selftest() -> int:
    rounds = check_rounds(FIXTURE)
    assert len(rounds) == 3, rounds                     # round 4, round 6, r10
    assert any("round 10" in r for r in rounds), rounds
    cites = check_citations(FIXTURE)
    assert len(cites) == 1 and "#1 has 3 follow-up" in cites[0], cites
    assert check_citations(FIXTURE, ignore={1}) == []
    assert check_ceiling(FIXTURE, 20) == []
    assert len(check_ceiling(FIXTURE, 3)) == 1
    ms = check_milestone(FIXTURE, "M1")
    assert len(ms) == 1 and "#7" in ms[0], ms
    assert check_milestone(FIXTURE, None)[0].startswith("milestone:")
    assert check_rounds([{"number": 9, "title": "arm 1 group 004 walkway", "state": "OPEN"}]) == []
    print("build_gates: selftest ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="src", help="JSON file of issues; default stdin")
    ap.add_argument("--played", help="the last milestone the owner played, e.g. M1")
    ap.add_argument("--max-open", type=int, default=20, help="open-issue ceiling (default 20)")
    ap.add_argument("--ignore", default="", help="comma-separated tracking/epic issue numbers to "
                                                 "exclude from the follow-up count")
    ap.add_argument("--selftest", action="store_true", help="run built-in checks and exit")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.src:
        with open(inside_work(args.src, "--from"), encoding="utf-8") as fh:
            raw = fh.read()
    else:
        raw = sys.stdin.read()
    data = json.loads(raw)
    issues = data.get("issues", data) if isinstance(data, dict) else data

    ignore = {int(n) for n in args.ignore.replace(",", " ").split() if n.strip()}
    violations = run(issues, args.played, args.max_open, ignore=ignore)
    for line in violations:
        print(f"  {line}")
    if violations:
        print(f"\nbuild_gates: {len(violations)} violation(s) across {len(issues)} issues. "
              f"Stop and change the approach; do not claim more work.")
        return 1
    print(f"build_gates: {len(issues)} issues, all counted gates clear")
    return 0


if __name__ == "__main__":
    sys.exit(main())
