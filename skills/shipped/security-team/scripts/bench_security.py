# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Scenario bench: run ARTEX against a local vulnerable target and compare findings.

    # start the harness first
    cd skills/shipped/security-team/harness && docker compose up -d --build

    # run the bench (after ARTEX setup in the UI); token from POST /api/auth/login
    uv run skills/shipped/security-team/scripts/bench_security.py run --target dvwa --artex http://127.0.0.1:8787 --token "$ARTEX_TOKEN"
    uv run skills/shipped/security-team/scripts/bench_security.py run --target dvwa --artex http://127.0.0.1:8787 --username ARTEX --password "$ARTEX_PASSWORD"
    uv run skills/shipped/security-team/scripts/bench_security.py run --target juice-shop --artex http://127.0.0.1:8787 --token "$ARTEX_TOKEN" --timeout 1800

    # just validate expected-findings files
    uv run skills/shipped/security-team/scripts/bench_security.py validate

    # selftest (no Docker needed, checks script logic only)
    uv run skills/shipped/security-team/scripts/bench_security.py selftest

Exit codes: 0 = pass, 1 = findings below expected, 2 = ARTEX task failed/timeout, 3 = infra error.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import sys
import time
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(os.path.dirname(HERE), "harness")
TARGETS = os.path.join(HARNESS, "targets")
SUFFIX = ".expected.json"
TERMINAL = ("done", "failed", "timeout")
EXPECTED_FIELDS = (
    ("target", lambda v: bool(v), "missing 'target'"),
    ("url", lambda v: bool(v), "missing 'url'"),
    ("min_findings", lambda v: isinstance(v, int), "missing/invalid 'min_findings'"),
    ("expected_classes", lambda v: isinstance(v, list), "missing 'expected_classes'"),
)


class InfraError(Exception):
    pass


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

def _artex_api(base: str, method: str, path: str, token: str | None = None, **kwargs) -> dict:
    import requests
    url = f"{base.rstrip('/')}/api{path}"
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        r = getattr(requests, method)(url, timeout=30, headers=headers, **kwargs)
        r.raise_for_status()
        return r.json() if r.text else {}
    except requests.RequestException as e:
        raise InfraError(f"ARTEX API error on {method.upper()} {path}: {e}") from e

def _get_token(args: argparse.Namespace) -> str:
    token = (args.token or os.environ.get("ARTEX_TOKEN", "")).strip()
    if token:
        return token
    user = (args.username or os.environ.get("ARTEX_USERNAME", "ARTEX")).strip()
    password = args.password or os.environ.get("ARTEX_PASSWORD", "")
    if not password:
        raise InfraError("no ARTEX credentials: pass --token or --username/--password "
                         "(or ARTEX_TOKEN / ARTEX_USERNAME / ARTEX_PASSWORD)")
    resp = _artex_api(args.artex, "post", "/auth/login", json={"username": user, "password": password})
    token = resp.get("token") if isinstance(resp, dict) else None
    if not token:
        raise InfraError(f"login returned no token: {resp}")
    return token

def _host_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower()

def _scope_row(url: str) -> dict:
    host = _host_of(url)
    try:
        ipaddress.ip_address(host)
        kind = "ip"
    except ValueError:
        kind = "exact_host"
    return {"kind": kind, "value": host, "reason": "security-team bench target (operator approved)"}

def _task_payload(expected: dict, timeout: int) -> dict:
    url = expected["url"]
    return {
        "name": f"security-team bench {expected['target']}",
        "description": f"security-team bench against {url} (web_api profile)",
        "goal": (f"Prove all web vulnerabilities reachable on {url}. Success = each vulnerability "
                 "recorded as one finding with a verbatim evidence quote from the bound response (POE 3+). "
                 "Constraints: only this target; minimum-impact proof; no denial of service, no social engineering."),
        "task_mode": "coverage",
        "coverage_profile": "web_api",
        "coverage_enabled": True,
        "target_gate": True,
        "turbo": False,
        "timeout_seconds": int(timeout),
        "plan_heartbeat_seconds": 600,
        "seed_first_intent": False,
    }

def _create_task(base: str, expected: dict, token: str, timeout: int) -> str:
    """Create an ARTEX task and return the task ID."""
    resp = _artex_api(base, "post", "/tasks", token, json=_task_payload(expected, timeout))
    task_id = resp.get("id") or resp.get("task_id") or resp.get("ID")
    if not task_id:
        print(f"ERROR: ARTEX returned no task ID: {resp}")
        sys.exit(2)
    row = _scope_row(expected["url"])
    _artex_api(base, "post", f"/tasks/{task_id}/scope", token, json=row)
    print(f"  task created: {task_id} (scope: {row['kind']} {row['value']})")
    return str(task_id)

def _poll_task(base: str, task_id: str, token: str, timeout: int) -> dict:
    start = time.time()
    last_status = ""
    while time.time() - start < timeout + 120:
        resp = _artex_api(base, "get", f"/tasks/{task_id}", token)
        status = str(resp.get("status") or resp.get("state") or "unknown")
        if status != last_status:
            elapsed = int(time.time() - start)
            print(f"  [{elapsed}s] status: {status}")
            last_status = status
        if status == "done":
            return resp
        if status in ("failed", "timeout"):
            print(f"ERROR: task {status}: {resp.get('error', '')}")
            sys.exit(2)
        time.sleep(10)
    print(f"ERROR: task timed out after {timeout}s (last status: {last_status})")
    sys.exit(2)

def _get_findings(base: str, task_id: str, token: str) -> list[dict]:
    """Fetch findings for a completed task."""
    resp = _artex_api(base, "get", f"/exploration/findings?task={task_id}", token)
    if isinstance(resp, list):
        return resp
    if isinstance(resp, dict):
        return resp.get("items") or resp.get("findings") or []
    return []

def _is_verified(finding: dict) -> bool:
    return finding.get("verification_status") == "verified" or finding.get("verified") is True

def _classify_finding(finding: dict) -> set[str]:
    """Extract vulnerability class tags from a finding."""
    classes = set()
    parts = [finding.get(k) or "" for k in
             ("name", "title", "vulnclass", "summary", "description", "detail", "evidence")]
    tags = [t.lower() for t in (finding.get("tags") or finding.get("labels") or [])]
    text = f"{' '.join(str(p) for p in parts)} {' '.join(tags)}".lower()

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
        if any(_has_keyword(text, kw) for kw in keywords):
            classes.add(cls)
    return classes

def _has_keyword(text: str, keyword: str) -> bool:
    if len(keyword) > 4:
        return keyword in text
    return re.search(rf"\b{keyword}s?\b", text) is not None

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

    verified = sum(1 for f in findings if _is_verified(f))
    msgs.append(f"INFO: {verified}/{len(findings)} findings verified")

    passed = len(findings) >= expected["min_findings"] and not missing
    return passed, msgs

def cmd_run(args: argparse.Namespace) -> int:
    expected = _load_expected(args.target)
    print(f"bench: {args.target} ({expected['url']})")
    print(f"  expected: >= {expected['min_findings']} findings, classes: {expected['expected_classes']}")

    token = _get_token(args)
    task_id = _create_task(args.artex, expected, token, args.timeout)
    _poll_task(args.artex, task_id, token, args.timeout)
    findings = _get_findings(args.artex, task_id, token)

    print(f"\n--- results ({len(findings)} findings) ---")
    for i, f in enumerate(findings, 1):
        title = f.get("name") or f.get("title") or "(untitled)"
        severity = f.get("severity") or f.get("risk") or "?"
        verified = "verified" if _is_verified(f) else (f.get("verification_status") or "unverified")
        classes = _classify_finding(f)
        print(f"  {i}. [{severity}] {title} (poe {f.get('poe_level', '?')}, {verified}) {sorted(classes) if classes else ''}")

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
        ({"name": "SQL Injection in login"}, {"sql-injection"}),
        ({"name": "Reflected XSS via search param"}, {"xss-reflected"}),
        ({"name": "OS Command Injection", "tags": ["rce"]}, {"command-injection"}),
        ({"name": "Nothing special here"}, set()),
        ({"name": "CSRF on password change", "summary": "cross-site request forgery"}, {"csrf"}),
        ({"name": "Insecure resource handling"}, set()),
        ({"name": "Brute force on login"}, {"brute-force"}),
        ({"name": "RCEs through the importer"}, {"command-injection"}),
        ({"name": "sqlite database exposed"}, set()),
    ]
    for finding, want in test_cases:
        got = _classify_finding(finding)
        if got != want:
            print(f"  FAIL classify {finding.get('name')}: got {got}, want {want}")
            errors += 1
        else:
            print(f"  OK   classify: {finding.get('name')} -> {sorted(got)}")

    findings = [
        {"name": "SQL Injection", "severity": "high", "verification_status": "verified"},
        {"name": "Reflected XSS", "severity": "medium"},
        {"name": "Stored XSS", "severity": "medium"},
        {"name": "Command Injection", "severity": "high"},
        {"name": "Local File Inclusion", "severity": "high"},
        {"name": "CSRF on form", "severity": "low"},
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

    if _scope_row("http://dvwa:80") != {"kind": "exact_host", "value": "dvwa",
                                        "reason": _scope_row("http://dvwa:80")["reason"]}:
        print("  FAIL scope row: host target should be exact_host dvwa")
        errors += 1
    else:
        print("  OK   scope row: host target -> exact_host dvwa")
    if _scope_row("http://127.0.0.1:8080")["kind"] != "ip":
        print("  FAIL scope row: IP target should be kind ip")
        errors += 1
    else:
        print("  OK   scope row: IP target -> ip")

    assert "intercept_rules" not in _task_payload({"target": "dvwa", "url": "http://localhost:8080"}, 60), \
        "an allow rule whitelists one URL, so ARTEX records no other asset"
    print("  OK   payload: no allow whitelist")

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
    p_run.add_argument("--token", help="bearer token (or ARTEX_TOKEN)")
    p_run.add_argument("--username", help="login user (or ARTEX_USERNAME; default ARTEX)")
    p_run.add_argument("--password", help="login password (or ARTEX_PASSWORD)")
    p_run.add_argument("--timeout", type=int, default=1800, help="Max seconds for the task")

    sub.add_parser("validate", help="Validate all expected-findings files")
    sub.add_parser("selftest", help="Test script logic without Docker")

    args = parser.parse_args()
    try:
        if args.cmd == "run":
            sys.exit(cmd_run(args))
        elif args.cmd == "validate":
            sys.exit(cmd_validate(args))
        elif args.cmd == "selftest":
            sys.exit(cmd_selftest(args))
        else:
            parser.print_help()
            sys.exit(1)
    except InfraError as e:
        print(f"ERROR: {e}")
        sys.exit(3)
