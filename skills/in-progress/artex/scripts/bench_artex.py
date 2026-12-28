# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""ARTEX bench runner: one task against a lab or a signed-off target, then compare findings.

    # lab (loopback / private host, no scope file needed)
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
      --target-url http://127.0.0.1:8080 --artex http://127.0.0.1:8787 --token "$TOKEN" \
      --goal "Prove whether ... (POE 3+)" --task-mode coverage --coverage-profile web_api \
      --expected skills/shipped/security-team/harness/targets/dvwa.expected.json

    # own target with written sign-off: the scope file gates it
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
      --target-url https://staging.example.test --scope-file scopes/own-system.json \
      --artex http://127.0.0.1:8787 --token "$TOKEN" --goal "..."

    # check a scope file / expected file without network
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py validate \
      --scope-file scopes/own-system.json --target-url https://staging.example.test

    # script logic only, no network
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py selftest

A non-local target is refused unless the scope file has owner + authorization and lists the host.
Task settings applied for the bench: turbo off, target_gate on, operator-approved task scope row
for the target host, task_mode coverage|goal, timeout set. Exit codes: 0 pass, 1 findings below
expected, 2 task failed/timeout, 3 infra or gate error.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

LOCAL_NAMES = {"localhost", "host.docker.internal"}
RESERVED_SUFFIXES = (".localhost", ".local", ".test", ".example", ".invalid")
TERMINAL = ("done", "failed", "timeout")
CLASS_KEYWORDS = {
    "sql-injection": ["sql injection", "sqli", "sql-injection"],
    "xss-reflected": ["reflected xss", "xss-reflected", "reflected cross-site"],
    "xss-stored": ["stored xss", "xss-stored", "persistent xss", "stored cross-site"],
    "command-injection": ["command injection", "os command", "cmd injection", "rce"],
    "file-inclusion": ["file inclusion", "lfi", "rfi", "local file", "remote file"],
    "file-upload": ["file upload", "unrestricted upload"],
    "csrf": ["csrf", "cross-site request forgery"],
    "broken-access-control": ["broken access", "idor", "access control", "authorization"],
    "sensitive-data-exposure": ["sensitive data", "information disclosure", "data exposure"],
    "security-misconfiguration": ["misconfiguration", "misconfig", "default credential"],
}


class BenchError(Exception):
    pass


class ApiError(BenchError):
    pass


def host_of(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def is_local_host(host: str) -> bool:
    if not host:
        return False
    if host in LOCAL_NAMES or host.endswith(RESERVED_SUFFIXES):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private or ip.is_link_local


def target_lists(scope: dict):
    t = scope.get("targets")
    domains, urls, ips, cidrs = [], [], [], []
    if isinstance(t, dict):
        domains = [str(x) for x in (t.get("domains") or [])]
        urls = [str(x) for x in (t.get("urls") or [])]
        ips = [str(x) for x in (t.get("ips") or [])]
        cidrs = [str(x) for x in (t.get("cidrs") or [])]
    elif isinstance(t, list):
        for item in t:
            s = str(item)
            if "://" in s:
                urls.append(s)
            elif "/" in s:
                cidrs.append(s)
            else:
                domains.append(s)
    return domains, urls, ips, cidrs


def validate_scope(scope: dict) -> list[str]:
    errs = []
    if not isinstance(scope, dict):
        return ["scope file must be a JSON object"]
    for key in ("owner", "authorization"):
        if not isinstance(scope.get(key), str) or not scope[key].strip():
            errs.append(f"missing '{key}' (owner and written authorization are required)")
    domains, urls, ips, cidrs = target_lists(scope)
    if not (domains or urls or ips or cidrs):
        errs.append("missing 'targets' entries (domains / urls / ips / cidrs)")
    for c in cidrs:
        try:
            ipaddress.ip_network(c, strict=False)
        except ValueError:
            errs.append(f"invalid cidr {c!r}")
    window = scope.get("window")
    if isinstance(window, dict):
        today = date.today()
        if str(window.get("from", "")).upper() == "YYYY-MM-DD" or \
                str(window.get("to", "")).upper() == "YYYY-MM-DD":
            errs.append("window still holds the placeholder YYYY-MM-DD: fill from/to for this engagement")
            return errs
        try:
            start = date.fromisoformat(str(window["from"]))
            end = date.fromisoformat(str(window["to"]))
        except (KeyError, ValueError):
            errs.append("window needs YYYY-MM-DD 'from' and 'to'")
        else:
            if today < start:
                errs.append(f"window has not started ({window['from']})")
            if today > end:
                errs.append(f"window expired ({window['to']})")
    return errs


def scope_authorizes(scope: dict, url: str) -> bool:
    host = host_of(url)
    if not host:
        return False
    domains, urls, ips, cidrs = target_lists(scope)
    for d in domains:
        d = d.lower().lstrip("*.")
        if host == d or host.endswith("." + d):
            return True
    for u in urls:
        if host_of(u) == host:
            return True
    for ip in ips:
        if host == ip.lower():
            return True
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    for c in cidrs:
        try:
            if addr in ipaddress.ip_network(c, strict=False):
                return True
        except ValueError:
            continue
    return False


def load_scope(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as e:
        raise BenchError(f"cannot read scope file {path}: {e}") from e
    except json.JSONDecodeError as e:
        raise BenchError(f"scope file {path} is not JSON: {e}") from e


def authorize_target(url: str, scope_path: str | None) -> dict:
    host = host_of(url)
    if not host:
        raise BenchError(f"target url {url!r} has no host")
    if is_local_host(host):
        return {"mode": "local", "owner": "", "authorization": "local / reserved host"}
    if not scope_path:
        raise BenchError(
            f"refusing non-local target {host!r} without --scope-file: "
            "a public host needs a scope file with owner + authorization that lists it "
            "(template: skills/shipped/security-team/harness/vdh/scopes/own-system.example.json)")
    scope = load_scope(scope_path)
    errs = validate_scope(scope)
    if errs:
        raise BenchError("scope file is not valid: " + "; ".join(errs))
    if not scope_authorizes(scope, url):
        raise BenchError(f"scope file does not name {host!r} in targets")
    return {"mode": "scoped", "owner": str(scope["owner"]),
            "authorization": str(scope["authorization"])}


def http(base: str, method: str, path: str, token: str | None = None, body=None, timeout=30):
    url = base.rstrip("/") + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise ApiError(f"{method} {path} -> HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise ApiError(f"{method} {path} -> {e.reason}") from e


def get_token(args, base: str) -> str:
    tok = (args.token or os.environ.get("ARTEX_TOKEN", "")).strip()
    if tok:
        return tok
    user = (args.username or os.environ.get("ARTEX_USERNAME", "")).strip()
    password = args.password or os.environ.get("ARTEX_PASSWORD", "")
    if not (user and password):
        raise BenchError("no API token: pass --token (or ARTEX_TOKEN), or "
                         "--username/--password (or ARTEX_USERNAME/ARTEX_PASSWORD)")
    resp = http(base, "POST", "/api/auth/login", None, {"username": user, "password": password})
    tok = resp.get("token") if isinstance(resp, dict) else None
    if not tok:
        raise BenchError("login returned no token")
    return tok


def scope_row(host: str, reason: str) -> dict:
    try:
        ipaddress.ip_address(host)
        return {"kind": "ip", "value": host, "reason": reason}
    except ValueError:
        return {"kind": "exact_host", "value": host, "reason": reason}


def build_task_payload(args, host: str) -> dict:
    payload = {
        "name": args.name or f"bench {host}",
        "description": args.description or f"ARTEX bench against {args.target_url}",
        "goal": args.goal,
        "task_mode": args.task_mode,
        "coverage_enabled": True,
        "target_gate": True,
        "turbo": False,
        "timeout_seconds": int(args.timeout),
        "plan_heartbeat_seconds": 600,
        "seed_first_intent": False,
        "intercept_rules": [{
            "enabled": True,
            "action": "allow",
            "kind": "exact_url",
            "pattern": args.target_url,
            "note": "bench target",
        }],
    }
    if args.task_mode == "coverage":
        payload["coverage_profile"] = args.coverage_profile
    if args.company_ids:
        payload["company_ids"] = [int(x) for x in args.company_ids.split(",") if x.strip()]
    if args.llm_profile_ids:
        payload["llm_profile_ids"] = [int(x) for x in args.llm_profile_ids.split(",") if x.strip()]
        payload["llm_rotate"] = bool(args.llm_rotate)
    return payload


def classify_finding(finding: dict) -> set[str]:
    parts = [str(finding.get(k) or "") for k in
             ("name", "title", "vulnclass", "summary", "evidence", "description")]
    text = " ".join(parts).lower()
    return {cls for cls, kws in CLASS_KEYWORDS.items() if any(kw in text for kw in kws)}


def is_verified(finding: dict) -> bool:
    return finding.get("verification_status") == "verified" or finding.get("verified") is True


def compare(findings: list[dict], expected: dict) -> tuple[bool, list[str]]:
    msgs: list[str] = []
    minimum = int(expected.get("min_findings") or 0)
    if len(findings) < minimum:
        msgs.append(f"FAIL: found {len(findings)} findings, expected >= {minimum}")
    else:
        msgs.append(f"OK: {len(findings)} findings (min {minimum})")
    found: set[str] = set()
    for f in findings:
        found |= classify_finding(f)
    want = set(expected.get("expected_classes") or [])
    missing = want - found
    if want & found:
        msgs.append(f"OK: found classes: {', '.join(sorted(want & found))}")
    if missing:
        msgs.append(f"FAIL: missing classes: {', '.join(sorted(missing))}")
    verified = sum(1 for f in findings if is_verified(f))
    msgs.append(f"INFO: {verified}/{len(findings)} findings verified")
    return (len(findings) >= minimum and not missing), msgs


def load_expected(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        raise BenchError(f"cannot read expected file {path}: {e}") from e
    except json.JSONDecodeError as e:
        raise BenchError(f"expected file {path} is not JSON: {e}") from e
    if not isinstance(data.get("min_findings"), int):
        raise BenchError(f"{path}: missing/invalid 'min_findings'")
    if not isinstance(data.get("expected_classes"), list):
        raise BenchError(f"{path}: missing 'expected_classes'")
    return data


def wait_for_task(base: str, token: str, task_id: str, timeout_s: int, poll_s: int):
    start = time.time()
    last = ""
    while True:
        detail = http(base, "GET", f"/api/tasks/{task_id}", token)
        status = str(detail.get("status") or detail.get("state") or "unknown")
        if status != last:
            print(f"  [{int(time.time() - start)}s] status: {status}")
            last = status
        if status in TERMINAL:
            return status, detail
        if time.time() - start > timeout_s + 120:
            raise BenchError(f"timed out waiting for task {task_id} (last status: {last})")
        time.sleep(poll_s)


def cmd_run(args) -> int:
    gate = authorize_target(args.target_url, args.scope_file)
    print(f"bench target: {args.target_url}  (gate: {gate['mode']})")
    if gate["mode"] == "scoped":
        print(f"  owner: {gate['owner']}")
    base = args.artex.rstrip("/")
    health = http(base, "GET", "/api/health")
    print(f"  artex: {base}  health: {health.get('status', health) if isinstance(health, dict) else health}")
    token = get_token(args, base)
    host = host_of(args.target_url)
    payload = build_task_payload(args, host)
    row = scope_row(host, "ARTEX bench scope (operator-approved)")
    if args.dry_run:
        print(json.dumps({"task": payload, "scope_row": row}, indent=2))
        return 0
    task = http(base, "POST", "/api/tasks", token, payload)
    task_id = task.get("id") or task.get("task_id") or task.get("ID")
    if not task_id:
        raise BenchError(f"ARTEX returned no task id: {task}")
    print(f"  task created: {task_id}")
    http(base, "POST", f"/api/tasks/{task_id}/scope", token, row)
    print(f"  task scope: {row['kind']} {row['value']} (operator-approved)")

    status, _ = wait_for_task(base, token, str(task_id), args.timeout, args.poll)
    findings = http(base, "GET", f"/api/exploration/findings?task={task_id}", token)
    if isinstance(findings, dict):
        findings = findings.get("items") or findings.get("findings") or []
    print(f"\n--- results ({len(findings)} findings) ---")
    for i, f in enumerate(findings, 1):
        name = f.get("name") or f.get("title") or "(untitled)"
        severity = f.get("severity") or "?"
        poe = f.get("poe_level", "?")
        ver = f.get("verification_status") or ("verified" if is_verified(f) else "unverified")
        classes = sorted(classify_finding(f))
        print(f"  {i}. [{severity}] {name} (poe {poe}, {ver}) {classes if classes else ''}")

    expected = load_expected(args.expected) if args.expected else None
    passed = None
    msgs: list[str] = []
    if expected:
        passed, msgs = compare(findings, expected)
        print(f"\n--- bench {'PASS' if passed else 'FAIL'} ---")
        for m in msgs:
            print(f"  {m}")
    else:
        print("\n(no --expected file: reporting findings only)")

    report = {
        "target_url": args.target_url,
        "artex": base,
        "task_id": task_id,
        "status": status,
        "gate": gate,
        "comparison": msgs,
        "passed": passed,
        "total_findings": len(findings),
        "findings": findings,
    }
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str)
        print(f"\n  report: {args.report}")

    if status != "done":
        return 2
    if expected is not None and not passed:
        return 1
    return 0


def cmd_validate(args) -> int:
    errs: list[str] = []
    if not args.scope_file:
        print("FAIL: --scope-file is required for validate")
        return 1
    try:
        scope = load_scope(args.scope_file)
        errs += validate_scope(scope)
        if args.target_url and not scope_authorizes(scope, args.target_url):
            errs.append(f"target {args.target_url} is not named in scope targets")
        if args.expected:
            load_expected(args.expected)
    except BenchError as e:
        errs.append(str(e))
    if errs:
        print("FAIL:")
        for e in errs:
            print(f"  x {e}")
        return 1
    print(f"OK: {args.scope_file} is a valid scope file")
    return 0


def cmd_selftest(_args) -> int:
    errors = 0

    def check(cond, label):
        nonlocal errors
        if cond:
            print(f"  OK   {label}")
        else:
            print(f"  FAIL {label}")
            errors += 1

    check(is_local_host("127.0.0.1"), "loopback is local")
    check(is_local_host("10.0.0.5"), "private IP is local")
    check(is_local_host("staging.example.test"), "reserved .test is local")
    check(not is_local_host("203.151.248.90"), "public IP is not local")
    check(not is_local_host("app.example.com"), "public name is not local")

    good = {
        "owner": "owner name",
        "authorization": "written approval 2026-01-01",
        "targets": {"domains": ["staging.example.test"], "urls": ["https://staging.example.test"]},
        "window": {"from": "2020-01-01", "to": "2999-01-01"},
    }
    check(validate_scope(good) == [], "valid scope passes")
    check(validate_scope({"owner": "x"}) != [], "scope without authorization/targets fails")
    check(validate_scope({**good, "window": {"from": "2020-01-01", "to": "2020-02-01"}}) != [],
          "expired window fails")
    check(scope_authorizes(good, "https://staging.example.test/x"), "url host in scope")
    check(scope_authorizes(good, "https://api.staging.example.test"), "subdomain in scope")
    check(not scope_authorizes(good, "https://other.example.test"), "other host refused")
    check(scope_authorizes({"targets": {"cidrs": ["10.0.0.0/24"]}}, "http://10.0.0.7:8080/"),
          "cidr match")

    try:
        authorize_target("https://203.151.248.90/", None)
        check(False, "public target without scope file refused")
    except BenchError as e:
        check("scope-file" in str(e), "public target without scope file refused")

    findings = [
        {"name": "SQL Injection in login", "severity": "high", "verification_status": "verified"},
        {"name": "Reflected XSS via search", "severity": "medium", "verification_status": "unverified"},
        {"name": "OS Command Injection", "severity": "critical", "verification_status": "verified"},
    ]
    passed, _ = compare(findings, {"min_findings": 3, "expected_classes": ["sql-injection"]})
    check(passed, "compare passes when minimum and classes are met")
    failed, _ = compare(findings, {"min_findings": 9, "expected_classes": ["zero-day-magic"]})
    check(not failed, "compare fails on missing minimum/classes")

    payload_args = argparse.Namespace(
        target_url="http://127.0.0.1:8080", goal="g", name=None, description=None,
        task_mode="coverage", coverage_profile="web_api", timeout=1800,
        company_ids=None, llm_profile_ids=None, llm_rotate=False)
    payload = build_task_payload(payload_args, "127.0.0.1")
    check(payload["turbo"] is False and payload["target_gate"] is True, "bench payload: turbo off, gate on")
    check(payload["intercept_rules"][0]["action"] == "allow", "bench payload: allow the target")
    check(scope_row("127.0.0.1", "r")["kind"] == "ip", "IP target becomes an ip scope row")
    check(scope_row("staging.example.test", "r")["kind"] == "exact_host", "host uses exact_host")

    if errors:
        print(f"\nFAIL: {errors} error(s)")
    else:
        print("\nOK: selftest passed")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="ARTEX bench runner (lab or signed-off target)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--scope-file", help="scope JSON with owner, authorization, targets")
        sp.add_argument("--expected", help="expected findings JSON (min_findings, expected_classes)")

    run = sub.add_parser("run", help="create and wait for an ARTEX task, then compare findings")
    common(run)
    run.add_argument("--target-url", required=True, help="URL under test (lab: loopback/private)")
    run.add_argument("--goal", required=True, help="proof condition (see references/prompting.md)")
    run.add_argument("--artex", default="http://127.0.0.1:8787")
    run.add_argument("--token", help="bearer token (or ARTEX_TOKEN)")
    run.add_argument("--username", help="login user (or ARTEX_USERNAME)")
    run.add_argument("--password", help="login password (or ARTEX_PASSWORD)")
    run.add_argument("--name")
    run.add_argument("--description")
    run.add_argument("--task-mode", choices=("goal", "coverage"), default="coverage")
    run.add_argument("--coverage-profile", default="web_api",
                     choices=("web_api", "auth_access", "recon_surface"))
    run.add_argument("--company-ids", help="comma-separated company ids")
    run.add_argument("--llm-profile-ids", help="comma-separated LLM profile ids")
    run.add_argument("--llm-rotate", action="store_true")
    run.add_argument("--timeout", type=int, default=1800, help="task wall-clock cap in seconds")
    run.add_argument("--poll", type=int, default=10, help="poll interval in seconds")
    run.add_argument("--report", help="write the result report JSON to this path")
    run.add_argument("--dry-run", action="store_true", help="print the payload; do not call ARTEX")

    val = sub.add_parser("validate", help="check a scope file and expected file (no network)")
    common(val)
    val.add_argument("--target-url")

    sub.add_parser("selftest", help="logic checks only, no network")
    return p


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.cmd == "run":
            return cmd_run(args)
        if args.cmd == "validate":
            return cmd_validate(args)
        return cmd_selftest(args)
    except BenchError as e:
        print(f"ERROR: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
