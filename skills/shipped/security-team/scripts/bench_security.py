# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Scenario bench: run ARTEX against a local vulnerable target and compare findings.

    # start the harness first
    cd skills/shipped/security-team/harness && docker compose up -d --build

    # run the bench (after ARTEX setup in the UI)
    uv run skills/shipped/security-team/scripts/bench_security.py run --target dvwa --artex http://127.0.0.1:8787
    uv run skills/shipped/security-team/scripts/bench_security.py run --target juice-shop --artex http://127.0.0.1:8787 --timeout 600

    # just validate expected-findings files
    uv run skills/shipped/security-team/scripts/bench_security.py validate

    # selftest (no Docker needed, checks script logic only)
    uv run skills/shipped/security-team/scripts/bench_security.py selftest

Exit codes: 0 = pass, 1 = findings below expected, 2 = ARTEX task failed/timeout, 3 = infra error.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(os.path.dirname(HERE), "harness")
TARGETS = os.path.join(HARNESS, "targets")
SUFFIX = ".expected.json"
EXPECTED_FIELDS = (
    ("target", lambda v: bool(v), "missing 'target'"),
    ("url", lambda v: bool(v), "missing 'url'"),
    ("min_findings", lambda v: isinstance(v, int), "missing/invalid 'min_findings'"),
    ("expected_classes", lambda v: isinstance(v, list), "missing 'expected_classes'"),
)


def known_targets() -> list[str]:
    return sorted(fn[: -len(SUFFIX)] for fn in os.listdir(TARGETS) if fn.endswith(SUFFIX))


def safe_target(name: str) -> str:
    if name not in known_targets():
        raise argparse.ArgumentTypeError(f"unknown target {name!r}; known: {', '.join(known_targets())}")
    return name


def _load_expected(target: str) -> dict:
    path = os.path.join(TARGETS, f"{safe_target(target)}{SUFFIX}")
    if not os.path.isfile(path):
        print(f"ERROR: no expected findings at {path}")
        sys.exit(3)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _artex_api(base: str, method: str, path: str, **kwargs) -> dict:
    import requests
    url = f"{base.rstrip('/')}/api{path}"
    try:
        r = getattr(requests, method)(url, timeout=30, **kwargs)
        r.raise_for_status()
        return r.json() if r.text else {}
    except requests.RequestException as e:
        print(f"ARTEX API error: {e}")
        sys.exit(3)


def _create_task(base: str, expected: dict) -> str:
    """Create an ARTEX task and return the task ID."""
    payload = {
        "goal": f"Find all web vulnerabilities on {expected['url']}",
        "targets": [expected["url"]],
        "noise": "aggressive",
    }
    resp = _artex_api(base, "post", "/tasks", json=payload)
    task_id = resp.get("id") or resp.get("task_id")
    if not task_id:
        print(f"ERROR: ARTEX returned no task ID: {resp}")
        sys.exit(2)
    print(f"  task created: {task_id}")
    return task_id


def _poll_task(base: str, task_id: str, timeout: int) -> dict:
    """Poll until the task completes or times out."""
    start = time.time()
    last_status = ""
    while time.time() - start < timeout:
        resp = _artex_api(base, "get", f"/tasks/{task_id}")
        status = resp.get("status", "unknown")
        if status != last_status:
            elapsed = int(time.time() - start)
            print(f"  [{elapsed}s] status: {status}")
            last_status = status
        if status in ("completed", "done", "finished"):
            return resp
        if status in ("failed", "error", "cancelled"):
            print(f"ERROR: task {status}: {resp.get('error', '')}")
            sys.exit(2)
        time.sleep(10)
    print(f"ERROR: task timed out after {timeout}s (last status: {last_status})")
    sys.exit(2)


def _get_findings(base: str, task_id: str) -> list[dict]:
    """Fetch findings for a completed task."""
    resp = _artex_api(base, "get", f"/tasks/{task_id}/findings")
    findings = resp if isinstance(resp, list) else resp.get("findings", [])
    return findings


def _classify_finding(finding: dict) -> set[str]:
    """Extract vulnerability class tags from a finding."""
    classes = set()
    title = (finding.get("title") or finding.get("name") or "").lower()
    desc = (finding.get("description") or finding.get("detail") or "").lower()
    tags = [t.lower() for t in (finding.get("tags") or finding.get("labels") or [])]
    text = f"{title} {desc} {' '.join(tags)}"

    mapping = {
        "sql-injection": ["sql injection", "sqli", "sql-injection"],
        "xss-reflected": ["reflected xss", "xss-reflected", "reflected cross-site"],
        "xss-stored": ["stored xss", "xss-stored", "persistent xss", "stored cross-site"],
        "command-injection": ["command injection", "os command", "cmd injection", "rce"],
        "file-inclusion": ["file inclusion", "lfi", "rfi", "local file", "remote file"],
        "file-upload": ["file upload", "unrestricted upload"],
        "csrf": ["csrf", "cross-site request forgery"],
        "brute-force": ["brute force", "brute-force", "credential stuffing"],
        "broken-access-control": ["broken access", "idor", "access control", "authorization"],
        "sensitive-data-exposure": ["sensitive data", "information disclosure", "data exposure"],
        "security-misconfiguration": ["misconfiguration", "misconfig", "default credential"],
    }
    for cls, keywords in mapping.items():
        if any(kw in text for kw in keywords):
            classes.add(cls)
    return classes


def _compare(findings: list[dict], expected: dict) -> tuple[bool, list[str]]:
    """Compare findings against expected. Returns (passed, messages)."""
    msgs: list[str] = []

    if len(findings) < expected["min_findings"]:
        msgs.append(f"FAIL: found {len(findings)} findings, expected >= {expected['min_findings']}")
    else:
        msgs.append(f"OK: {len(findings)} findings (min {expected['min_findings']})")

    all_classes: set[str] = set()
    for f in findings:
        all_classes |= _classify_finding(f)

    expected_classes = set(expected.get("expected_classes", []))
    found = expected_classes & all_classes
    missing = expected_classes - all_classes

    if found:
        msgs.append(f"OK: found classes: {', '.join(sorted(found))}")
    if missing:
        msgs.append(f"FAIL: missing classes: {', '.join(sorted(missing))}")

    verified = sum(1 for f in findings if f.get("verified") or f.get("status") == "verified")
    msgs.append(f"INFO: {verified}/{len(findings)} findings verified")

    passed = len(findings) >= expected["min_findings"] and not missing
    return passed, msgs


def cmd_run(args: argparse.Namespace) -> int:
    expected = _load_expected(args.target)
    print(f"bench: {args.target} ({expected['url']})")
    print(f"  expected: >= {expected['min_findings']} findings, classes: {expected['expected_classes']}")

    task_id = _create_task(args.artex, expected)
    _poll_task(args.artex, task_id, args.timeout)
    findings = _get_findings(args.artex, task_id)

    print(f"\n--- results ({len(findings)} findings) ---")
    for i, f in enumerate(findings, 1):
        title = f.get("title") or f.get("name") or "(untitled)"
        severity = f.get("severity") or f.get("risk") or "?"
        verified = "verified" if (f.get("verified") or f.get("status") == "verified") else "unverified"
        classes = _classify_finding(f)
        print(f"  {i}. [{severity}] {title} ({verified}) {sorted(classes) if classes else ''}")

    passed, msgs = _compare(findings, expected)
    print(f"\n--- bench {'PASS' if passed else 'FAIL'} ---")
    for m in msgs:
        print(f"  {m}")

    report = {
        "target": args.target,
        "artex": args.artex,
        "task_id": task_id,
        "total_findings": len(findings),
        "findings": findings,
        "comparison": msgs,
        "passed": passed,
    }
    report_path = os.path.join(HARNESS, f"bench-{safe_target(args.target)}-report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(f"\n  report: {report_path}")

    return 0 if passed else 1


def cmd_validate(_args: argparse.Namespace) -> int:
    """Validate all expected-findings files."""
    ok = True
    for name in known_targets():
        fn = f"{name}{SUFFIX}"
        try:
            with open(os.path.join(TARGETS, fn), encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"  FAIL  {fn}: {e}")
            ok = False
            continue
        problems = [msg for key, valid, msg in EXPECTED_FIELDS if not valid(data.get(key))]
        if problems:
            print(f"  FAIL  {fn}: {'; '.join(problems)}")
            ok = False
        else:
            print(f"  OK  {fn}: {data['target']} -> {len(data['expected_classes'])} classes")
    return 0 if ok else 1


def cmd_selftest(_args: argparse.Namespace) -> int:
    """Test script logic without Docker."""
    errors = 0

    for bad in ("../../etc/passwd", "dvwa/../x", ""):
        try:
            safe_target(bad)
            print(f"  FAIL target {bad!r} accepted")
            errors += 1
        except argparse.ArgumentTypeError:
            print(f"  OK   target {bad!r} rejected")

    test_cases = [
        ({"title": "SQL Injection in login"}, {"sql-injection"}),
        ({"title": "Reflected XSS via search param"}, {"xss-reflected"}),
        ({"title": "OS Command Injection", "tags": ["rce"]}, {"command-injection"}),
        ({"title": "Nothing special here"}, set()),
        ({"title": "CSRF on password change", "description": "cross-site request forgery"}, {"csrf"}),
    ]
    for finding, want in test_cases:
        got = _classify_finding(finding)
        if got != want:
            print(f"  FAIL classify {finding.get('title')}: got {got}, want {want}")
            errors += 1
        else:
            print(f"  OK   classify: {finding.get('title')} -> {sorted(got)}")

    findings = [
        {"title": "SQL Injection", "severity": "high", "verified": True},
        {"title": "Reflected XSS", "severity": "medium"},
        {"title": "Stored XSS", "severity": "medium"},
        {"title": "Command Injection", "severity": "high"},
        {"title": "Local File Inclusion", "severity": "high"},
        {"title": "CSRF on form", "severity": "low"},
    ]
    expected = {
        "min_findings": 5,
        "expected_classes": ["sql-injection", "xss-reflected", "command-injection"],
    }
    passed, msgs = _compare(findings, expected)
    if not passed:
        print(f"  FAIL compare: should pass, got {msgs}")
        errors += 1
    else:
        print(f"  OK   compare: passed with {len(findings)} findings")

    expected_fail = {
        "min_findings": 20,
        "expected_classes": ["sql-injection", "zero-day-magic"],
    }
    passed_f, _ = _compare(findings, expected_fail)
    if passed_f:
        print("  FAIL compare: should fail on min_findings and missing class")
        errors += 1
    else:
        print("  OK   compare: correctly failed")

    print("\n  validating expected-findings files:")
    errors += cmd_validate(_args)

    if errors:
        print(f"\nFAIL: {errors} error(s)")
    else:
        print("\nOK: selftest passed")
    return 1 if errors else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pentesting scenario bench")
    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run", help="Run ARTEX against a target and compare findings")
    p_run.add_argument("--target", required=True, type=safe_target, help="Target name (matches <name>.expected.json)")
    p_run.add_argument("--artex", default="http://127.0.0.1:8787", help="ARTEX base URL")
    p_run.add_argument("--timeout", type=int, default=300, help="Max seconds to wait for task")

    sub.add_parser("validate", help="Validate all expected-findings files")
    sub.add_parser("selftest", help="Test script logic without Docker")

    args = parser.parse_args()
    if args.cmd == "run":
        sys.exit(cmd_run(args))
    elif args.cmd == "validate":
        sys.exit(cmd_validate(args))
    elif args.cmd == "selftest":
        sys.exit(cmd_selftest(args))
    else:
        parser.print_help()
        sys.exit(1)
