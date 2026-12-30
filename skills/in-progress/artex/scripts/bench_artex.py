# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""ARTEX bench runner: one task against a lab or a signed-off target, then compare findings.

    # harness lab (loopback, localhost, host.docker.internal, dvwa, juice-shop: no scope file)
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
      --target-url http://dvwa:80 --artex http://127.0.0.1:8787 --token "$TOKEN" \
      --goal "Prove whether ... (POE 3+)" --task-mode coverage --coverage-profile web_api \
      --expected skills/shipped/security-team/harness/targets/dvwa.expected.json

    # any other target, private addresses and .local names included: the scope file gates it
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
      --target-url https://staging.example.test --scope-file scopes/own-system.json \
      --artex http://127.0.0.1:8787 --token "$TOKEN" --goal "..."

    # check a scope file / expected file without network
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py validate \
      --scope-file scopes/own-system.json --target-url https://staging.example.test

    # script logic only, no network
    uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py selftest

A scope file needs owner and authorization (the template's text is refused), a window that holds
today and targets that list the host. excluded_endpoints become task block rules, and both
exclusion lists become task deny constraints. Scope, expected and report files must sit inside the
folder the script runs from. ARTEX grants scope to the first host a goal names, so the goal sent
starts with the target URL; a grant for any other host pauses the task.
Task settings applied for the bench: turbo off, target_gate on, operator-approved task scope row
for the target host, task_mode coverage|goal, timeout set. Exit codes: 0 pass, 1 findings below
expected, 2 task failed/timeout, 3 infra or gate error.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import ipaddress
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

LAB_HOSTS = ("localhost", "host.docker.internal", "dvwa", "juice-shop")
TERMINAL = ("done", "failed", "timeout")
DECODE_PASSES = 5
EXCLUDED_PATHS = "excluded_endpoints"
EXCLUDED_TESTS = "excluded_test_types"
KNOWN_EXCLUSIONS = (EXCLUDED_PATHS, EXCLUDED_TESTS, "excluded_finding_classes")
LITERAL_PATH = re.compile(r"/(?!/)[^\s*?#{}]*")
TEMPLATE_TEXT = (
    "นามสมมุติ",
    "written approval from the system owner for the targets and dates below",
    "system owner name and role",
    "written approval reference for the targets and dates",
)
INJECTION_SWITCHES = ("constraints_inject_planner", "constraints_inject_worker")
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


def check_url_text(url: str) -> None:
    if any(c == "\\" or c.isspace() or not c.isprintable() for c in url):
        raise BenchError(f"target url {url!r} holds a backslash, whitespace or control character: "
                         "URL parsers disagree on its host")
    try:
        _ = urllib.parse.urlsplit(url).port
    except ValueError as e:
        raise BenchError(f"target url {url!r} is not a valid URL: {e}") from e


def is_local_host(host: str) -> bool:
    if host in LAB_HOSTS:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_loopback if ip.version == 4 else ip == ipaddress.IPv6Address("::1")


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


def signature_errors(scope: dict) -> list[str]:
    errs = []
    for key in ("owner", "authorization"):
        value = scope.get(key)
        if not isinstance(value, str) or not value.strip():
            errs.append(f"missing '{key}' (owner and written authorization are required)")
        elif any(text in value.casefold() for text in TEMPLATE_TEXT):
            errs.append(f"'{key}' is still the template text: the system owner fills it in")
    return errs


def target_errors(scope: dict) -> list[str]:
    errs = []
    domains, urls, ips, cidrs = target_lists(scope)
    if not (domains or urls or ips or cidrs):
        errs.append("missing 'targets' entries (domains / urls / ips / cidrs)")
    for c in cidrs:
        try:
            ipaddress.ip_network(c, strict=False)
        except ValueError:
            errs.append(f"invalid cidr {c!r}")
    return errs


def window_errors(window) -> list[str]:
    if not isinstance(window, dict):
        return ["missing 'window' {from, to} with YYYY-MM-DD dates"]
    if "YYYY-MM-DD" in (str(window.get("from")).upper(), str(window.get("to")).upper()):
        return ["window still holds the placeholder YYYY-MM-DD: fill from/to for this engagement"]
    try:
        start = date.fromisoformat(str(window["from"]))
        end = date.fromisoformat(str(window["to"]))
    except (KeyError, ValueError):
        return ["window needs YYYY-MM-DD 'from' and 'to'"]
    if date.today() < start:
        return [f"window has not started ({window['from']})"]
    if date.today() > end:
        return [f"window expired ({window['to']})"]
    return []


def exclusion_errors(scope: dict) -> list[str]:
    errs = [f"unknown key {k!r}: the exclusion lists are {', '.join(KNOWN_EXCLUSIONS)}"
            for k in scope if k.startswith("exclu") and k not in KNOWN_EXCLUSIONS]
    for key in (EXCLUDED_PATHS, EXCLUDED_TESTS):
        values = scope.get(key, [])
        if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
            errs.append(f"'{key}' must be a list of non-empty strings")
        elif key == EXCLUDED_PATHS:
            errs += [f"excluded endpoint {v!r} cannot be enforced: write a literal path such as /admin/delete"
                     for v in values if not LITERAL_PATH.fullmatch(v)]
    return errs


def validate_scope(scope: dict) -> list[str]:
    if not isinstance(scope, dict):
        return ["scope file must be a JSON object"]
    return (signature_errors(scope) + target_errors(scope)
            + window_errors(scope.get("window")) + exclusion_errors(scope))


def scope_authorizes(scope: dict, url: str) -> bool:
    host = host_of(url)
    if not host:
        return False
    domains, urls, ips, cidrs = target_lists(scope)
    for d in domains:
        d = d.lower().lstrip("*.")
        if d and (host == d or host.endswith("." + d)):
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


def normal_path(path: str) -> str:
    """One spelling for the ways a server may read a path: decoded, dot segments resolved, lower case."""
    for _ in range(DECODE_PASSES):
        path = urllib.parse.unquote(path)
    if path != urllib.parse.unquote(path):
        raise BenchError(f"{path}: percent-encoded more than {DECODE_PASSES} times")
    parts: list[str] = []
    for segment in path.replace("\\", "/").split("/"):
        name = segment.split(";")[0]
        if name == "..":
            del parts[-1:]
        elif name not in ("", "."):
            parts.append(name)
    return "/" + "/".join(parts).lower()


def excluding_entry(scope: dict, url: str) -> str | None:
    target = normal_path(urllib.parse.urlsplit(url).path)
    for entry in scope.get(EXCLUDED_PATHS, []):
        blocked = normal_path(entry).rstrip("/")
        if target == blocked or target.startswith(blocked + "/"):
            return entry
    return None


def inside_cwd(path: str) -> str:
    """CLI paths come from an agent, so the script reads and writes only inside the folder it runs from."""
    base = os.path.realpath(os.getcwd())
    full = os.path.realpath(path)
    if not full.startswith(base + os.sep):
        raise BenchError(f"{path}: outside the current folder ({base}); run from a folder that contains it")
    return full


def load_scope(path: str) -> dict:
    try:
        with open(inside_cwd(path), encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as e:
        raise BenchError(f"cannot read scope file {path}: {e}") from e
    except json.JSONDecodeError as e:
        raise BenchError(f"scope file {path} is not JSON: {e}") from e


def authorize_target(url: str, scope_path: str | None) -> dict:
    check_url_text(url)
    host = host_of(url)
    if not host:
        raise BenchError(f"target url {url!r} has no host")
    if not scope_path:
        if is_local_host(host):
            return {"mode": "local", "owner": "", "authorization": "loopback or lab host"}
        raise BenchError(
            f"refusing target {host!r} without --scope-file: only loopback addresses and "
            f"{', '.join(LAB_HOSTS)} need none; any other host needs a scope file with owner, "
            "authorization and window that lists it "
            "(template: skills/shipped/security-team/harness/vdh/scopes/own-system.example.json)")
    scope = load_scope(scope_path)
    errs = validate_scope(scope)
    if errs:
        raise BenchError("scope file is not valid: " + "; ".join(errs))
    if not scope_authorizes(scope, url):
        raise BenchError(f"scope file does not name {host!r} in targets")
    entry = excluding_entry(scope, url)
    if entry:
        raise BenchError(f"target is under the excluded endpoint {entry!r}")
    return {"mode": "scoped", "owner": str(scope["owner"]),
            "authorization": str(scope["authorization"]),
            EXCLUDED_PATHS: scope.get(EXCLUDED_PATHS, []),
            EXCLUDED_TESTS: scope.get(EXCLUDED_TESTS, [])}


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


def build_task_payload(args, host: str, gate: dict) -> dict:
    payload = {
        "name": args.name or f"bench {host}",
        "description": args.description or f"ARTEX bench against {args.target_url}",
        "goal": f"Target: {args.target_url}\n{args.goal}",
        "task_mode": args.task_mode,
        "coverage_enabled": True,
        "target_gate": True,
        "turbo": False,
        "timeout_seconds": int(args.timeout),
        "plan_heartbeat_seconds": 600,
        "seed_first_intent": False,
    }
    if args.task_mode == "coverage":
        payload["coverage_profile"] = args.coverage_profile
    if args.llm_profile_ids:
        payload["llm_profile_ids"] = [int(x) for x in args.llm_profile_ids.split(",") if x.strip()]
        payload["llm_rotate"] = bool(args.llm_rotate)
    if gate.get(EXCLUDED_PATHS):
        payload["intercept_rules"] = [
            {"enabled": True, "action": "block", "kind": "fuzzy_url",
             "pattern": "/" + path.strip("/"), "note": f"scope file {EXCLUDED_PATHS}"}
            for path in gate[EXCLUDED_PATHS]]
    return payload


def scope_constraints(gate: dict) -> list[dict]:
    texts = []
    if gate.get(EXCLUDED_PATHS):
        texts.append("Never send a request to these endpoints or anything under them: "
                     + ", ".join(gate[EXCLUDED_PATHS]))
    if gate.get(EXCLUDED_TESTS):
        texts.append("Never perform these test types: " + ", ".join(gate[EXCLUDED_TESTS]))
    return [{"kind": "deny", "text": f"{text} (excluded by the signed scope file)."} for text in texts]


def require_constraint_injection(base: str, token: str) -> None:
    settings = http(base, "GET", "/api/settings", token)
    off = [key for key in INJECTION_SWITCHES if settings.get(key) is False]
    if off:
        raise BenchError(f"ARTEX has {', '.join(off)} off, so {EXCLUDED_TESTS} would not reach every "
                         "agent: turn it on in the ARTEX settings")


def classify_finding(finding: dict) -> set[str]:
    parts = [str(finding.get(k) or "") for k in
             ("name", "title", "vulnclass", "summary", "evidence", "description")]
    text = " ".join(parts).lower()
    return {cls for cls, kws in CLASS_KEYWORDS.items() if any(has_keyword(text, kw) for kw in kws)}


def has_keyword(text: str, keyword: str) -> bool:
    if len(keyword) > 4:
        return keyword in text
    return re.search(rf"\b{keyword}s?\b", text) is not None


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
        with open(inside_cwd(path), encoding="utf-8") as fh:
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


def one_spelling(host: str) -> str:
    try:
        return ipaddress.ip_address(host).compressed
    except ValueError:
        return host.lower().rstrip(".")


def require_only_target_granted(base: str, token: str, task_id: str, host: str) -> None:
    """ARTEX grants operator scope to the first host the goal names; only the gated one may get it."""
    rows = http(base, "GET", f"/api/tasks/{task_id}/scope", token).get("scope") or []
    granted = {one_spelling(r.get("domain") or r.get("net", "").split("/")[0] or r.get("value", ""))
               for r in rows if r.get("approved_by_operator")}
    others = granted - {"", one_spelling(host)}
    if others:
        raise BenchError(f"ARTEX granted scope to {', '.join(sorted(others))} from --goal, which the gate "
                         "did not check: name the --target-url host first in the goal")


def start_task(base: str, token: str, payload: dict, constraints: list[dict], row: dict) -> str:
    task = http(base, "POST", "/api/tasks", token, payload)
    task_id = task.get("id") or task.get("task_id") or task.get("ID")
    if not task_id:
        raise BenchError(f"ARTEX returned no task id: {task}")
    print(f"  task created: {task_id}")
    try:
        require_only_target_granted(base, token, task_id, row["value"])
        for constraint in constraints:
            http(base, "POST", f"/api/tasks/{task_id}/constraints", token, constraint)
        http(base, "POST", f"/api/tasks/{task_id}/scope", token, row)
    except Exception as failed:
        try:
            http(base, "POST", f"/api/tasks/{task_id}/control", token, {"action": "pause"})
        except Exception as e:
            raise BenchError(f"{failed}; PAUSE TASK {task_id} BY HAND, the pause failed: {e}") from failed
        raise BenchError(f"{failed}; task {task_id} is paused") from failed
    print(f"  task scope: {row['kind']} {row['value']} (operator-approved), "
          f"{len(constraints)} deny constraint(s)")
    return str(task_id)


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


def fetch_findings(base: str, token: str, task_id: str) -> list[dict]:
    findings = http(base, "GET", f"/api/exploration/findings?task={task_id}", token)
    if isinstance(findings, dict):
        return findings.get("items") or findings.get("findings") or []
    return findings


def print_findings(findings: list[dict]) -> None:
    print(f"\n--- results ({len(findings)} findings) ---")
    for i, f in enumerate(findings, 1):
        name = f.get("name") or f.get("title") or "(untitled)"
        severity = f.get("severity") or "?"
        poe = f.get("poe_level", "?")
        ver = f.get("verification_status") or ("verified" if is_verified(f) else "unverified")
        classes = sorted(classify_finding(f))
        print(f"  {i}. [{severity}] {name} (poe {poe}, {ver}) {classes if classes else ''}")


def report_comparison(findings: list[dict], expected: dict | None):
    if not expected:
        print("\n(no --expected file: reporting findings only)")
        return None, []
    passed, msgs = compare(findings, expected)
    print(f"\n--- bench {'PASS' if passed else 'FAIL'} ---")
    for m in msgs:
        print(f"  {m}")
    return passed, msgs


def cmd_run(args) -> int:
    gate = authorize_target(args.target_url, args.scope_file)
    report_path = inside_cwd(args.report) if args.report else None
    expected = load_expected(args.expected) if args.expected else None
    host = host_of(args.target_url)
    payload = build_task_payload(args, host, gate)
    constraints = scope_constraints(gate)
    row = scope_row(host, "ARTEX bench scope (operator-approved)")
    print(f"bench target: {args.target_url}  (gate: {gate['mode']})")
    if gate["mode"] == "scoped":
        print(f"  owner: {gate['owner']}")
    if args.dry_run:
        print(json.dumps({"task": payload, "constraints": constraints, "scope_row": row}, indent=2))
        return 0
    base = args.artex.rstrip("/")
    health = http(base, "GET", "/api/health")
    print(f"  artex: {base}  health: {health.get('status', health) if isinstance(health, dict) else health}")
    token = get_token(args, base)
    if gate.get(EXCLUDED_TESTS):
        require_constraint_injection(base, token)
    task_id = start_task(base, token, payload, constraints, row)

    status, _ = wait_for_task(base, token, task_id, args.timeout, args.poll)
    findings = fetch_findings(base, token, task_id)
    print_findings(findings)
    passed, msgs = report_comparison(findings, expected)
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
    if report_path:
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str)
        print(f"\n  report: {report_path}")

    if status != "done":
        return 2
    return 1 if passed is False else 0


def cmd_validate(args) -> int:
    errs: list[str] = []
    if not args.scope_file:
        print("FAIL: --scope-file is required for validate")
        return 1
    try:
        errs += validate_scope(load_scope(args.scope_file))
        if args.target_url and not errs:
            authorize_target(args.target_url, args.scope_file)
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


TEST_URL = "https://staging.example.test"
TEST_SCOPE = {
    "owner": "owner name",
    "authorization": "written approval 2026-01-01",
    "targets": {"domains": ["staging.example.test"], "urls": [TEST_URL]},
    "window": {"from": "2020-01-01", "to": "2999-01-01"},
}
TEST_EXCLUSIONS = {
    **TEST_SCOPE,
    EXCLUDED_PATHS: ["/payments/live", "/admin/delete/"],
    EXCLUDED_TESTS: ["denial-of-service"],
}


def temp_scope(scope: dict) -> str:
    with open("scope.json", "w", encoding="utf-8") as fh:
        json.dump(scope, fh)
    return "scope.json"


def refusal(url: str, scope: dict | None = None) -> str:
    """What the gate says about url: "" when it passes, else why it is refused."""
    try:
        authorize_target(url, None if scope is None else temp_scope(scope))
    except BenchError as e:
        return str(e)
    return ""


def fake_run(*extra: str, scope: dict | None = None, fail_on: str = "", replies: dict | None = None):
    """cmd_run against a fake ARTEX: (error text, the requests it made)."""
    calls: list = []

    def fake(_base, method, path, _token=None, body=None):
        calls.append((method, path, body))
        if fail_on and path.endswith(fail_on):
            raise TimeoutError("timed out")
        if path.startswith("/api/exploration/findings"):
            return []
        return (replies or {}).get((method, path), {"id": "7", "status": "done"})

    argv = ["run", "--target-url", TEST_URL, "--goal", "g", "--token", "t",
            "--scope-file", temp_scope(scope or TEST_SCOPE), *extra]
    args = build_parser().parse_args(argv)
    real = globals()["http"]
    globals()["http"] = fake
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_run(args)
    except BenchError as e:
        return str(e), calls
    finally:
        globals()["http"] = real
    return "", calls


def selftest_gate(check) -> None:
    for url in ("http://127.0.0.1:8080", "https://127.9.9.9/", "https://[::1]:3000/", "http://localhost:8080",
                "https://host.docker.internal:8080", "https://dvwa:80", "https://juice-shop:3000"):
        check(refusal(url) == "", f"no scope file needed: {url}")
    for url in ("https://10.0.0.5/", "https://192.168.1.10/", "https://169.254.169.254/latest/", "https://[fe80::1]/",
                "https://[2002:808:808::1]/", "https://[::ffff:127.0.0.1]/", "https://dc01.corp.local/",
                "https://intranet.corp/", TEST_URL, "https://8.8.8.8/", "https://app.example.com/"):
        check("scope-file" in refusal(url), f"scope file required: {url}")
    for url in ("https://8.8.8.8\\.test/", "https://8.8.8.8\\@127.0.0.1/", "https://127.0.0.1 /",
                "https://127.0.0.1/\ta", "https://127.0.0.1/\x00", "https://[::1]:80.evil.test/"):
        check("target url" in refusal(url), f"ambiguous URL refused: {url!r}")
    check("backslash" in refusal(TEST_URL + "\\@8.8.8.8/", TEST_SCOPE), "backslash refused with a scope file too")

    check(refusal(TEST_URL, TEST_SCOPE) == "", "signed scope passes")
    unsigned = {k: v for k, v in TEST_SCOPE.items() if k != "window"}
    bad = {
        "missing window": unsigned,
        "misspelled window": {**unsigned, "windows": TEST_SCOPE["window"]},
        "string window": {**unsigned, "window": "until 2999-01-01"},
        "expired window": {**TEST_SCOPE, "window": {"from": "2020-01-01", "to": "2020-02-01"}},
        "placeholder window": {**TEST_SCOPE, "window": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"}},
        "no authorization": {**TEST_SCOPE, "authorization": ""},
        "template owner": {**TEST_SCOPE, "owner": "system owner: ทดสอบ นามสมมุติ (sign-off on file)"},
        "template authorization": {**TEST_SCOPE, "authorization": "Written approval from the system owner "
                                   "for the targets and dates below. Copy this file per system."},
        "bench.md placeholder": {**TEST_SCOPE, "owner": "<system owner name and role>"},
    }
    for label, scope in bad.items():
        check("not valid" in refusal(TEST_URL, scope), f"refused: {label}")

    check(scope_authorizes(TEST_SCOPE, TEST_URL + "/x"), "url host in scope")
    check(scope_authorizes(TEST_SCOPE, "https://api.staging.example.test"), "subdomain in scope")
    check(not scope_authorizes(TEST_SCOPE, "https://other.example.test"), "other host refused")
    check(scope_authorizes({"targets": {"cidrs": ["10.0.0.0/24"]}}, "https://10.0.0.7:8080/"), "cidr match")
    check(not scope_authorizes({"targets": {"domains": ["*"]}}, "https://anything.org./"), "domain '*' names no host")


def selftest_exclusions(check) -> None:
    for path in ("/admin/delete", "/Admin/Delete/7", "/admin%2Fdelete", "/admin%252Fdelete",
                 "//admin/./x/../delete", "/admin;v=1/delete"):
        check("excluded endpoint" in refusal(TEST_URL + path, TEST_EXCLUSIONS), f"excluded target refused: {path}")
    deep = "/%" + "25" * DECODE_PASSES + "61dmin/delete"
    check("percent-encoded" in refusal(TEST_URL + deep, TEST_EXCLUSIONS), "too deeply encoded target refused")
    for path in ("/", "/admin", "/admin/deleted-items"):
        check(refusal(TEST_URL + path, TEST_EXCLUSIONS) == "", f"not excluded: {path}")
    for entry in ("/api/*/x", "/orders/{id}", "/p?a=1", "admin", TEST_URL + "/admin", "//host/x"):
        check("literal path" in refusal(TEST_URL, {**TEST_SCOPE, EXCLUDED_PATHS: [entry]}),
              f"unenforceable entry refused: {entry}")
    check("must be a list" in refusal(TEST_URL, {**TEST_SCOPE, EXCLUDED_TESTS: "physical-access"}),
          "exclusions must be lists")
    check("unknown key" in refusal(TEST_URL, {**TEST_SCOPE, "excluded_endpoint": ["/x"]}),
          "misspelled exclusion key refused")

    argv = ["validate", "--scope-file", temp_scope(TEST_EXCLUSIONS), "--target-url", TEST_URL + "/admin/delete"]
    with contextlib.redirect_stdout(io.StringIO()):
        code = cmd_validate(build_parser().parse_args(argv))
    check(code == 1, "validate refuses an excluded target")


def selftest_run(check) -> None:
    error, calls = fake_run(scope=TEST_EXCLUSIONS)
    posts = [(path, body) for method, path, body in calls if method == "POST"]
    constraints = [body for path, body in posts if path.endswith("/constraints")]
    check(not error and [path for path, _ in posts] == [
        "/api/tasks", "/api/tasks/7/constraints", "/api/tasks/7/constraints", "/api/tasks/7/scope"],
        "run sends the task, both constraints, then the scope row")
    check([(r["action"], r["kind"], r["pattern"]) for r in posts[0][1].get("intercept_rules", [])]
          == [("block", "fuzzy_url", "/payments/live"), ("block", "fuzzy_url", "/admin/delete")],
          "excluded endpoints become block rules")
    texts = " ".join(body["text"] for body in constraints)
    check({body["kind"] for body in constraints} == {"deny"} and "/admin/delete" in texts
          and "denial-of-service" in texts, "both exclusion lists become deny constraints")

    _, calls = fake_run()
    task = next(body for _, path, body in calls if path == "/api/tasks")
    check("intercept_rules" not in task and "company_ids" not in task, "no whitelist and no company scope")
    check(task["turbo"] is False and task["target_gate"] is True, "bench payload: turbo off, gate on")
    check(task["goal"].startswith(f"Target: {TEST_URL}\n"), "the target is the first host the goal names")
    run = build_parser().parse_args(["run", "--target-url", TEST_URL, "--goal", "g"])
    check(not hasattr(run, "company_ids"), "no --company-ids flag")

    off = {("GET", "/api/settings"): {"constraints_inject_worker": False}}
    error, calls = fake_run(scope=TEST_EXCLUSIONS, replies=off)
    check("constraints_inject_worker" in error and not any(method == "POST" for method, _, _ in calls),
          "no task when constraints would not reach the agents")
    pause = ("POST", "/api/tasks/7/control", {"action": "pause"})
    error, calls = fake_run(scope=TEST_EXCLUSIONS, fail_on="/constraints")
    check("task 7 is paused" in error and calls[-1] == pause, "task paused when an exclusion does not apply")

    def granted(row):
        return {("GET", "/api/tasks/7/scope"): {"scope": [{**row, "approved_by_operator": True}]}}

    for row in ({"domain": "other.example.test"}, {"net": "10.0.0.9/32"}):
        error, calls = fake_run(replies=granted(row))
        check("from --goal" in error and calls[-1] == pause, f"task paused when the goal grants {row}")
    error, _ = fake_run(replies=granted({"domain": "Staging.Example.Test."}))
    check(not error, "the target's own grant passes")

    error, calls = fake_run("--dry-run")
    check(not error and not calls, "--dry-run makes no request")
    for flag in ("--report", "--expected", "--scope-file"):
        error, calls = fake_run(flag, "../outside.json")
        check("outside the current folder" in error and not calls, f"{flag} outside the folder refused")


def selftest_compare(check) -> None:
    findings = [
        {"name": "SQL Injection in login", "severity": "high", "verification_status": "verified"},
        {"name": "Reflected XSS via search", "severity": "medium", "verification_status": "unverified"},
        {"name": "OS Command Injection", "severity": "critical", "verification_status": "verified"},
    ]
    passed, _ = compare(findings, {"min_findings": 3, "expected_classes": ["sql-injection"]})
    check(passed, "compare passes when minimum and classes are met")
    failed, _ = compare(findings, {"min_findings": 9, "expected_classes": ["zero-day-magic"]})
    check(not failed, "compare fails on missing minimum/classes")
    for name, want in (("RCE in upload handler", {"command-injection"}), ("Insecure resource handling", set()),
                       ("Brute force on login", set()), ("sqlite file exposed", set())):
        check(classify_finding({"name": name}) == want, f"classify: {name}")
    check(scope_row("127.0.0.1", "r")["kind"] == "ip", "IP target becomes an ip scope row")
    check(scope_row("staging.example.test", "r")["kind"] == "exact_host", "host uses exact_host")


def cmd_selftest(_args) -> int:
    errors = 0

    def check(cond, label):
        nonlocal errors
        if cond:
            print(f"  OK   {label}")
        else:
            print(f"  FAIL {label}")
            errors += 1

    here = os.getcwd()
    with tempfile.TemporaryDirectory() as workdir:
        os.chdir(workdir)
        try:
            for part in (selftest_gate, selftest_exclusions, selftest_run, selftest_compare):
                part(check)
        finally:
            os.chdir(here)

    if errors:
        print(f"\nFAIL: {errors} error(s)")
    else:
        print("\nOK: selftest passed")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="ARTEX bench runner (lab or signed-off target)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--scope-file", help="scope JSON with owner, authorization, window, targets "
                                             "(inside the current folder)")
        sp.add_argument("--expected", help="expected findings JSON (min_findings, expected_classes)")

    run = sub.add_parser("run", help="create and wait for an ARTEX task, then compare findings")
    common(run)
    run.add_argument("--target-url", required=True, help="URL under test (no scope file only for loopback/lab)")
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
    run.add_argument("--llm-profile-ids", help="comma-separated LLM profile ids")
    run.add_argument("--llm-rotate", action="store_true")
    run.add_argument("--timeout", type=int, default=1800, help="task wall-clock cap in seconds")
    run.add_argument("--poll", type=int, default=10, help="poll interval in seconds")
    run.add_argument("--report", help="write the result report JSON to this path (inside the current folder)")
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
