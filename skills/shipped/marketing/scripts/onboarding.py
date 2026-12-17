#!/usr/bin/env python3
"""Check an onboarding plan (TOON, see ../examples/onboarding/plan.toon) before it is handed over.

Checks: the activation event has its window, retention outcome and cohort; the model is one of the
five; evidence is "hypothesis" unless the cohort is mature; the checklist has 3 to 7 items, each
ticked by a product action, not by reading a tour; every empty state has a first action; a tour
other than "none" states its evidence; the metrics include activation rate and time to activation.

Run:  uv run --no-project python scripts/onboarding.py check <plan.toon>    exit code = failures
      uv run --no-project python scripts/onboarding.py --selftest
Stdlib only.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offer import load_toon  # noqa: E402

MODELS = {"freemium", "free-trial", "paid-trial", "money-back", "consultation"}
PASSIVE = re.compile(r"\b(tours?|slides?|tutorials?)\b")


def problems(plan):
    out = []
    for key in ("activation_event", "retention_outcome", "cohort"):
        if not str(plan.get(key, "")).strip():
            out.append(f"{key} is missing")
    window = plan.get("activation_window_days")
    if not (isinstance(window, int) and window > 0):
        out.append("activation_window_days must be a whole number of days above 0")
    if plan.get("model") not in MODELS:
        out.append(f"model must be one of {', '.join(sorted(MODELS))}")
    evidence = plan.get("evidence")
    if evidence not in ("hypothesis", "confirmed"):
        out.append("evidence must be hypothesis or confirmed")
    elif evidence == "confirmed" and plan.get("cohort_mature") != "yes":
        out.append("evidence is confirmed but cohort_mature is not yes: keep it a hypothesis")
    checklist = plan.get("checklist", [])
    if not 3 <= len(checklist) <= 7:
        out.append(f"checklist has {len(checklist)} items, keep it to 3 to 7")
    for item in checklist:
        done = str(item.get("completes_on", "")).strip().lower()
        if not done:
            out.append(f"checklist item '{item.get('item')}' has no completes_on")
        elif PASSIVE.search(done):
            out.append(f"checklist item '{item.get('item')}' ticks on '{done}': tick on a product action")
    for state in plan.get("empty_states", []):
        if not str(state.get("first_action", "")).strip():
            out.append(f"empty state '{state.get('screen')}' has no first action")
    tour = str(plan.get("tour", "none")).strip().lower()
    if tour != "none" and len(tour.split()) < 4:
        out.append("tour is not none: state the evidence for it (the step people can't finish, the test)")
    metrics = " | ".join(str(m).lower() for m in plan.get("metrics", []))
    for needed in ("activation rate", "time to activation"):
        if needed not in metrics:
            out.append(f"metrics must include {needed}")
    return out


def check(path):
    found = problems(load_toon(Path(path).read_text(encoding="utf-8")))
    for line in found:
        print(f"FAIL {line}")
    print("plan ok" if not found else f"{len(found)} failure(s)")
    return len(found)


def selftest():
    example = Path(__file__).resolve().parent.parent / "examples" / "onboarding" / "plan.toon"
    good = load_toon(example.read_text(encoding="utf-8"))
    assert problems(good) == [], problems(good)
    bad = dict(good, evidence="confirmed", model="trial", tour="yes", metrics=["signups"],
               checklist=[{"item": "watch intro", "completes_on": "tour viewed"}, {"item": "x", "completes_on": ""}],
               empty_states=[{"screen": "boards", "first_action": ""}])
    bad.pop("cohort")
    got = problems(bad)
    expected = ["cohort is missing", "model must be", "cohort_mature is not yes", "checklist has 2 items",
                "ticks on 'tour viewed'", "has no completes_on", "has no first action", "tour is not none",
                "include activation rate", "include time to activation"]
    for text in expected:
        assert any(text in line for line in got), (text, got)
    assert len(got) == len(expected), got
    real = dict(good, checklist=[{"item": i, "completes_on": c} for i, c in
                                 (("upload", "spreadsheet uploaded"), ("report", "first report viewed"), ("share", "link shared"))])
    assert problems(real) == [], problems(real)
    print("selftest ok")
    return 0


def main(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) == 2 and argv[0] == "check":
        return check(argv[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
