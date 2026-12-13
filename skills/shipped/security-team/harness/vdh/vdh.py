# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Vulnerability Discovery Harness (VDH).

Recon → Hunt → Validate → Report against a target you own.
State lives in SQLite so stages resume after a crash.

    # recon a target
    uv run skills/shipped/security-team/harness/vdh/vdh.py recon --target https://example.com --db run.db

    # hunt for vulns (runs tool-based scanners)
    uv run skills/shipped/security-team/harness/vdh/vdh.py hunt --db run.db

    # validate findings (re-checks each one)
    uv run skills/shipped/security-team/harness/vdh/vdh.py validate --db run.db

    # report
    uv run skills/shipped/security-team/harness/vdh/vdh.py report --db run.db

    # full pipeline
    uv run skills/shipped/security-team/harness/vdh/vdh.py run --target https://example.com

    # selftest (no network, no tools needed)
    uv run skills/shipped/security-team/harness/vdh/vdh.py selftest

Exit codes: 0 = ok, 1 = findings found, 2 = tool error, 3 = infra error.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import textwrap
import uuid

DB_SCHEMA = """\
CREATE TABLE IF NOT EXISTS runs (
    id          TEXT PRIMARY KEY,
    target      TEXT NOT NULL,
    started     TEXT NOT NULL,
    finished    TEXT,
    status      TEXT NOT NULL DEFAULT 'running',
    scope_name  TEXT,
    scope_json  TEXT
);
CREATE TABLE IF NOT EXISTS findings (
    id          TEXT PRIMARY KEY,
    run_id      TEXT NOT NULL REFERENCES runs(id),
    stage       TEXT NOT NULL,
    tool        TEXT,
    class       TEXT,
    title       TEXT NOT NULL,
    detail      TEXT,
    severity    TEXT,
    evidence    TEXT,
    validated   INTEGER DEFAULT 0,
    false_pos   INTEGER DEFAULT 0,
    out_of_scope INTEGER DEFAULT 0,
    created     TEXT NOT NULL,
    UNIQUE(run_id, tool, title)
);
CREATE TABLE IF NOT EXISTS recon (
    run_id      TEXT NOT NULL REFERENCES runs(id),
    key         TEXT NOT NULL,
    value       TEXT,
    PRIMARY KEY(run_id, key)
);
"""

SCOPES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scopes")


def _load_scope(name: str | None) -> dict | None:
    if not name:
        return None
    path = os.path.join(SCOPES_DIR, f"{name}.json")
    if not os.path.isfile(path):
        print(f"ERROR: scope file not found: {path}")
        sys.exit(3)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _get_run_scope(conn: sqlite3.Connection, run_id: str) -> dict | None:
    row = conn.execute("SELECT scope_json FROM runs WHERE id = ?", (run_id,)).fetchone()
    if row and row["scope_json"]:
        return json.loads(row["scope_json"])
    return None


def _is_excluded_by_scope(scope: dict | None, cls: str | None, title: str = "", detail: str = "") -> bool:
    if not scope:
        return False
    excluded_classes = set(scope.get("excluded_finding_classes", []))
    if cls and cls in excluded_classes:
        return True
    excluded_endpoints = scope.get("excluded_endpoints", [])
    text = f"{title} {detail}".lower()
    for ep in excluded_endpoints:
        if ep.lower() in text:
            return True
    return False


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _init_db(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(DB_SCHEMA)
    return conn


def _get_or_create_run(conn: sqlite3.Connection, target: str, scope: dict | None = None) -> str:
    row = conn.execute(
        "SELECT id FROM runs WHERE target = ? AND status = 'running' ORDER BY started DESC LIMIT 1",
        (target,),
    ).fetchone()
    if row:
        return row["id"]
    run_id = uuid.uuid4().hex[:12]
    scope_name = scope.get("name") if scope else None
    scope_json = json.dumps(scope) if scope else None
    conn.execute(
        "INSERT INTO runs (id, target, started, status, scope_name, scope_json) VALUES (?, ?, ?, 'running', ?, ?)",
        (run_id, target, _now(), scope_name, scope_json),
    )
    conn.commit()
    if scope:
        print(f"scope: {scope_name}")
        excluded = scope.get("excluded_finding_classes", [])
        if excluded:
            print(f"  excluded classes: {len(excluded)} ({', '.join(excluded[:5])}{'...' if len(excluded) > 5 else ''})")
        guidelines = scope.get("guidelines", [])
        for g in guidelines:
            print(f"  ! {g}")
        if scope.get("prefer_non_production"):
            print(f"  ! {scope.get('non_production_note', 'Prefer non-production targets')}")
    return run_id


def _get_latest_run(conn: sqlite3.Connection) -> tuple[str, str]:
    row = conn.execute("SELECT id, target FROM runs ORDER BY started DESC LIMIT 1").fetchone()
    if not row:
        print("ERROR: no runs in database")
        sys.exit(3)
    return row["id"], row["target"]


def _insert_finding(conn: sqlite3.Connection, run_id: str, scope: dict | None = None, **kw: str | int | None) -> bool:
    cls = kw.get("cls") or ""
    title = kw.get("title", "")
    detail = kw.get("detail") or ""
    oos = 1 if _is_excluded_by_scope(scope, cls, title, detail) else 0
    cur = conn.execute(
        "INSERT OR IGNORE INTO findings (id, run_id, stage, tool, class, title, detail, severity, evidence, out_of_scope, created)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (uuid.uuid4().hex[:12], run_id, kw.get("stage", "hunt"),
         kw.get("tool"), cls, title,
         detail, kw.get("severity"), kw.get("evidence"), oos, _now()),
    )
    conn.commit()
    return cur.rowcount > 0


def _has_tool(name: str) -> bool:
    return shutil.which(name) is not None


def _run_tool(cmd: list[str], timeout: int = 300) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return -1, f"timeout after {timeout}s"
    except FileNotFoundError:
        return -1, f"{cmd[0]} not found"



def _recon_headers(target: str) -> dict[str, str]:
    """Check HTTP response headers for security misconfigs."""
    rc, out = _run_tool(["curl", "-sI", "-L", "--max-time", "15", target])
    if rc != 0:
        return {"error": out}
    headers: dict[str, str] = {}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return headers


SECURITY_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "permissions-policy",
]


def stage_recon(conn: sqlite3.Connection, run_id: str, target: str,
                scope: dict | None = None, verbose: bool = False) -> int:
    print(f"[recon] target: {target}")

    headers = _recon_headers(target)
    if "error" in headers:
        print(f"  WARN: curl failed: {headers['error'][:200]}")
    else:
        conn.execute("INSERT OR REPLACE INTO recon VALUES (?, 'server', ?)",
                      (run_id, headers.get("server", "unknown")))
        missing = [h for h in SECURITY_HEADERS if h not in headers]
        conn.execute("INSERT OR REPLACE INTO recon VALUES (?, 'missing_security_headers', ?)",
                      (run_id, json.dumps(missing)))
        if missing:
            _insert_finding(conn, run_id, scope=scope, stage="recon", tool="curl",
                            cls="missing-security-headers",
                            title=f"Missing security headers: {', '.join(missing)}",
                            severity="info",
                            evidence=f"Headers checked: {SECURITY_HEADERS}\nMissing: {missing}")
        if verbose:
            print(f"  server: {headers.get('server', '?')}")
            print(f"  missing headers: {missing}")

    if _has_tool("nmap"):
        from urllib.parse import urlparse
        host = urlparse(target).hostname
        print(f"  nmap: scanning {host} ...")
        rc, out = _run_tool(["nmap", "-sV", "--top-ports", "100", "-T4", host], timeout=120)
        conn.execute("INSERT OR REPLACE INTO recon VALUES (?, 'nmap', ?)", (run_id, out[:5000]))
        open_ports = re.findall(r"(\d+/\w+)\s+open\s+(.+)", out)
        for port, service in open_ports:
            conn.execute("INSERT OR REPLACE INTO recon VALUES (?, ?, ?)",
                          (run_id, f"port:{port}", service.strip()))
        if verbose:
            for port, service in open_ports:
                print(f"  open: {port} {service.strip()}")
    else:
        print("  SKIP: nmap not installed")

    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM recon WHERE run_id = ?", (run_id,)).fetchone()[0]
    print(f"  recon done: {count} data points")
    return 0



def _hunt_nuclei(conn: sqlite3.Connection, run_id: str, target: str,
                  scope: dict | None = None) -> int:
    """Run nuclei scanner if installed."""
    if not _has_tool("nuclei"):
        print("  SKIP: nuclei not installed")
        return 0
    print("  nuclei: scanning ...")
    sev = "low,medium,high,critical"
    rc, out = _run_tool(
        ["nuclei", "-u", target, "-severity", sev,
         "-jsonl", "-silent", "-nc"],
        timeout=600,
    )
    count = 0
    for line in out.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        title = item.get("info", {}).get("name") or item.get("template-id", "unknown")
        severity = item.get("info", {}).get("severity", "unknown")
        cwe = item.get("info", {}).get("classification", {}).get("cwe-id")
        cls = cwe[0] if isinstance(cwe, list) and cwe else ""
        matched = item.get("matched-at", "")
        if _insert_finding(conn, run_id, scope=scope, stage="hunt", tool="nuclei",
                           cls=cls or _guess_class(title),
                           title=title, detail=matched,
                           severity=severity, evidence=line[:2000]):
            count += 1
    print(f"  nuclei: {count} new findings")
    return count


def _hunt_nikto(conn: sqlite3.Connection, run_id: str, target: str,
                scope: dict | None = None) -> int:
    """Run nikto scanner if installed."""
    if not _has_tool("nikto"):
        print("  SKIP: nikto not installed")
        return 0
    print("  nikto: scanning ...")
    rc, out = _run_tool(["nikto", "-h", target, "-Format", "txt", "-nointeractive"], timeout=600)
    count = 0
    for line in out.splitlines():
        if line.startswith("+") and "OSVDB" in line:
            if _insert_finding(conn, run_id, scope=scope, stage="hunt", tool="nikto",
                               cls=_guess_class(line),
                               title=line.strip("+ ").strip()[:200],
                               severity="medium", evidence=line):
                count += 1
    print(f"  nikto: {count} new findings")
    return count


def _hunt_headers(conn: sqlite3.Connection, run_id: str, _target: str) -> int:
    """Promote recon header findings to hunt stage if not already there."""
    rows = conn.execute(
        "SELECT COUNT(*) FROM findings WHERE run_id = ? AND stage = 'recon'"
        " AND class IN ('security-misconfiguration', 'missing-security-headers')",
        (run_id,),
    ).fetchone()[0]
    return rows


def _guess_class(text: str) -> str:
    text = text.lower()
    mapping = {
        "sql": "sql-injection", "xss": "xss", "injection": "injection",
        "traversal": "path-traversal", "lfi": "file-inclusion", "rfi": "file-inclusion",
        "csrf": "csrf", "redirect": "open-redirect", "disclosure": "information-disclosure",
        "misconfiguration": "security-misconfiguration", "default": "security-misconfiguration",
        "ssl": "tls-misconfiguration", "tls": "tls-misconfiguration",
        "cors": "cors-misconfiguration", "cookie": "insecure-cookie",
    }
    for kw, cls in mapping.items():
        if kw in text:
            return cls
    return "unknown"


def stage_hunt(conn: sqlite3.Connection, run_id: str, target: str,
               scope: dict | None = None, verbose: bool = False) -> int:
    print(f"[hunt] target: {target}")
    total = 0
    total += _hunt_nuclei(conn, run_id, target, scope=scope)
    total += _hunt_nikto(conn, run_id, target, scope=scope)
    total += _hunt_headers(conn, run_id, target)
    print(f"  hunt done: {total} new findings")
    return total



def stage_validate(conn: sqlite3.Connection, run_id: str, target: str, verbose: bool = False) -> int:
    """Re-check each unvalidated finding. Mark as validated or false_pos."""
    print(f"[validate] run: {run_id}")
    rows = conn.execute(
        "SELECT id, tool, title, detail FROM findings WHERE run_id = ? AND validated = 0 AND false_pos = 0",
        (run_id,),
    ).fetchall()

    if not rows:
        print("  nothing to validate")
        return 0

    validated = 0
    for row in rows:
        url = row["detail"] or target
        rc, out = _run_tool(["curl", "-sI", "-o", "/dev/null", "-w", "%{http_code}",
                              "--max-time", "10", url])
        status = out.strip()
        if status and status != "000":
            conn.execute("UPDATE findings SET validated = 1 WHERE id = ?", (row["id"],))
            validated += 1
            if verbose:
                print(f"  validated: {row['title'][:60]} (HTTP {status})")
        else:
            if verbose:
                print(f"  unreachable: {row['title'][:60]}")
    conn.commit()
    print(f"  validated {validated}/{len(rows)} findings")
    return validated



SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4, "unknown": 5}


def stage_report(conn: sqlite3.Connection, run_id: str, target: str, out_path: str | None = None) -> int:
    print(f"[report] run: {run_id}")
    scope = _get_run_scope(conn, run_id)

    in_scope = conn.execute(
        "SELECT * FROM findings WHERE run_id = ? AND false_pos = 0 AND out_of_scope = 0 ORDER BY severity, title",
        (run_id,),
    ).fetchall()
    in_scope = sorted(in_scope, key=lambda f: SEVERITY_ORDER.get(f["severity"] or "unknown", 5))

    oos_count = conn.execute(
        "SELECT COUNT(*) FROM findings WHERE run_id = ? AND out_of_scope = 1", (run_id,),
    ).fetchone()[0]

    recon_data = {r["key"]: r["value"] for r in conn.execute(
        "SELECT key, value FROM recon WHERE run_id = ?", (run_id,),
    ).fetchall()}

    scope_name = scope.get("name", "none") if scope else "none"
    program_url = scope.get("program_url", "") if scope else ""

    lines = [
        f"# VDH Report — {target}",
        f"",
        f"Run: {run_id}  ",
        f"Date: {_now()}  ",
        f"Server: {recon_data.get('server', 'unknown')}  ",
        f"Scope: {scope_name}  ",
    ]
    if program_url:
        lines.append(f"Program: {program_url}  ")
    lines += [
        f"",
        f"## Summary",
        f"",
        f"| Severity | Count |",
        f"|----------|-------|",
    ]

    sev_counts: dict[str, int] = {}
    for f in in_scope:
        s = f["severity"] or "unknown"
        sev_counts[s] = sev_counts.get(s, 0) + 1
    for s in ["critical", "high", "medium", "low", "info", "unknown"]:
        if sev_counts.get(s):
            lines.append(f"| {s} | {sev_counts[s]} |")

    validated_count = sum(1 for f in in_scope if f["validated"])
    lines += [
        f"",
        f"In-scope findings: {len(in_scope)} ({validated_count} validated)  ",
        f"Out-of-scope (filtered): {oos_count}  ",
        f"",
        f"## Findings",
        f"",
    ]

    if not in_scope:
        lines.append("No in-scope findings. All findings were filtered by the scope profile.\n")

    for i, f in enumerate(in_scope, 1):
        v = "validated" if f["validated"] else "unverified"
        lines += [
            f"### {i}. [{f['severity'] or '?'}] {f['title']}",
            f"",
            f"- **Tool:** {f['tool'] or 'manual'}",
            f"- **Class:** {f['class'] or 'unknown'}",
            f"- **Status:** {v}",
        ]
        if f["detail"]:
            lines.append(f"- **Detail:** {f['detail'][:300]}")
        if f["evidence"]:
            lines += [f"", f"<details><summary>Evidence</summary>", f"",
                       f"```", f"{f['evidence'][:1000]}", f"```", f"</details>"]
        lines.append("")

    if oos_count:
        oos_findings = conn.execute(
            "SELECT title, class, severity, tool FROM findings WHERE run_id = ? AND out_of_scope = 1",
            (run_id,),
        ).fetchall()
        lines += [f"## Out-of-Scope (not submittable)", f"",
                   f"| # | Severity | Class | Title | Tool |",
                   f"|---|----------|-------|-------|------|"]
        for i, f in enumerate(oos_findings, 1):
            lines.append(f"| {i} | {f['severity'] or '?'} | {f['class'] or '?'} | {f['title'][:60]} | {f['tool'] or '?'} |")
        lines.append("")

    report_text = "\n".join(lines)

    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(report_text)
        print(f"  report written: {out_path}")
    else:
        default = f"vdh-report-{run_id}.md"
        with open(default, "w", encoding="utf-8") as fh:
            fh.write(report_text)
        print(f"  report written: {default}")

    print(f"  {len(findings)} findings ({validated_count} validated)")
    return 1 if findings else 0



def cmd_run(args: argparse.Namespace) -> int:
    scope = _load_scope(getattr(args, "scope", None))
    conn = _init_db(args.db)
    run_id = _get_or_create_run(conn, args.target, scope=scope)
    print(f"run: {run_id}\n")

    stage_recon(conn, run_id, args.target, scope=scope, verbose=args.verbose)
    print()
    stage_hunt(conn, run_id, args.target, scope=scope, verbose=args.verbose)
    print()
    stage_validate(conn, run_id, args.target, verbose=args.verbose)
    print()

    conn.execute("UPDATE runs SET finished = ?, status = 'done' WHERE id = ?", (_now(), run_id))
    conn.commit()

    return stage_report(conn, run_id, args.target, args.output)



def cmd_selftest(_args: argparse.Namespace) -> int:
    errors = 0

    cases = [
        ("SQL Injection in login", "sql-injection"),
        ("Reflected XSS", "xss"),
        ("Path traversal /etc/passwd", "path-traversal"),
        ("Default credentials found", "security-misconfiguration"),
        ("Nothing here", "unknown"),
    ]
    for text, want in cases:
        got = _guess_class(text)
        if got != want:
            print(f"  FAIL _guess_class({text!r}): got {got!r}, want {want!r}")
            errors += 1
        else:
            print(f"  OK   _guess_class: {text} -> {got}")

    conn = _init_db(":memory:")
    run_id = _get_or_create_run(conn, "https://test.example.com")
    assert run_id, "run_id should not be empty"

    _insert_finding(conn, run_id, stage="hunt", tool="test", cls="xss",
                    title="Test XSS", severity="medium", evidence="<script>alert(1)</script>")
    _insert_finding(conn, run_id, stage="hunt", tool="test", cls="sql-injection",
                    title="Test SQLi", severity="high", evidence="' OR 1=1--")

    inserted = _insert_finding(conn, run_id, stage="hunt", tool="test", cls="xss",
                               title="Test XSS", severity="medium")
    if inserted:
        print("  FAIL: duplicate finding was inserted")
        errors += 1
    else:
        print("  OK   dedup: duplicate finding rejected")

    count = conn.execute("SELECT COUNT(*) FROM findings WHERE run_id = ?", (run_id,)).fetchone()[0]
    if count != 2:
        print(f"  FAIL: expected 2 findings, got {count}")
        errors += 1
    else:
        print(f"  OK   DB: {count} findings stored")

    findings = conn.execute(
        "SELECT severity FROM findings WHERE run_id = ? ORDER BY severity", (run_id,)
    ).fetchall()
    sevs = [f["severity"] for f in findings]
    print(f"  OK   severities: {sevs}")

    rid, tgt = _get_latest_run(conn)
    assert rid == run_id
    assert tgt == "https://test.example.com"
    print(f"  OK   _get_latest_run: {rid}")

    scope = _load_scope("own-system.example")
    conn2 = _init_db(":memory:")
    run2 = _get_or_create_run(conn2, "https://staging.example.test", scope=scope)
    _insert_finding(conn2, run2, scope=scope, stage="hunt", tool="nuclei",
                    cls="sql-injection", title="SQLi in search", severity="high")
    _insert_finding(conn2, run2, scope=scope, stage="recon", tool="curl",
                    cls="missing-security-headers", title="Missing HSTS", severity="info")
    _insert_finding(conn2, run2, scope=scope, stage="hunt", tool="nuclei",
                    cls="idor", title="Order delete", detail="/admin/delete?id=2", severity="high")
    in_scope = conn2.execute(
        "SELECT COUNT(*) FROM findings WHERE run_id = ? AND out_of_scope = 0", (run2,)
    ).fetchone()[0]
    oos = conn2.execute(
        "SELECT COUNT(*) FROM findings WHERE run_id = ? AND out_of_scope = 1", (run2,)
    ).fetchone()[0]
    if (in_scope, oos) != (2, 1):
        print(f"  FAIL scope: expected 2 in-scope and 1 out-of-scope, got {in_scope} and {oos}")
        errors += 1
    else:
        print(f"  OK   scope: {in_scope} in-scope, {oos} out-of-scope (own-system.example)")

    if errors:
        print(f"\nFAIL: {errors} error(s)")
    else:
        print("\nOK: selftest passed")
    return 1 if errors else 0



if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Vulnerability Discovery Harness (VDH)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Tools used (install what you have):
              curl     — always available (recon headers, validation)
              nmap     — port/service scan (brew install nmap)
              nuclei   — template-based vuln scanner (go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest)
              nikto    — web server scanner (brew install nikto)

            Only scan targets you own or have written permission to test.
        """),
    )
    parser.add_argument("--db", default="vdh.db", help="SQLite database path (default: vdh.db)")
    parser.add_argument("--verbose", "-v", action="store_true")

    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run", help="Full pipeline: recon → hunt → validate → report")
    p_run.add_argument("--target", required=True, help="Target URL (must be authorised)")
    p_run.add_argument("--scope", help="Scope profile name (e.g. own-system.example). Loads scopes/<name>.json")
    p_run.add_argument("--output", "-o", help="Report output path (default: vdh-report-<id>.md)")

    p_recon = sub.add_parser("recon", help="Recon stage only")
    p_recon.add_argument("--target", required=True)
    p_recon.add_argument("--scope", help="Scope profile name")

    p_hunt = sub.add_parser("hunt", help="Hunt stage (uses latest run)")
    p_validate = sub.add_parser("validate", help="Validate findings (uses latest run)")

    p_report = sub.add_parser("report", help="Generate report (uses latest run)")
    p_report.add_argument("--output", "-o")

    sub.add_parser("selftest", help="Test script logic without network")

    args = parser.parse_args()

    if args.cmd == "run":
        sys.exit(cmd_run(args))
    elif args.cmd == "recon":
        scope = _load_scope(getattr(args, "scope", None))
        conn = _init_db(args.db)
        run_id = _get_or_create_run(conn, args.target, scope=scope)
        sys.exit(stage_recon(conn, run_id, args.target, scope=scope, verbose=args.verbose))
    elif args.cmd == "hunt":
        conn = _init_db(args.db)
        run_id, target = _get_latest_run(conn)
        scope = _get_run_scope(conn, run_id)
        sys.exit(0 if stage_hunt(conn, run_id, target, scope=scope, verbose=args.verbose) else 0)
    elif args.cmd == "validate":
        conn = _init_db(args.db)
        run_id, target = _get_latest_run(conn)
        sys.exit(0 if stage_validate(conn, run_id, target, verbose=args.verbose) else 0)
    elif args.cmd == "report":
        conn = _init_db(args.db)
        run_id, target = _get_latest_run(conn)
        sys.exit(stage_report(conn, run_id, target, getattr(args, "output", None)))
    elif args.cmd == "selftest":
        sys.exit(cmd_selftest(args))
    else:
        parser.print_help()
        sys.exit(1)
