#!/usr/bin/env python3
"""Smoke test a running stack: is the service really up, not just its container.

A container can be healthy while the app behind it can't log anyone in, can't reach its database
or returns 500 on every real call. This runs the checks a person would, from a smoke.toon spec
(see ../references/smoke.toon):

  base: https://app.example.test        prefix for every path that starts with /
  credentials: ~/.config/smoke/app.json  JSON body for the login check; chmod 600, outside the repo
  token_field: access_token             key in the login response holding the bearer token
  timeout: 10
  checks[N]{name,kind,target,status,contains,reject,auth,body}:
    health,http,GET /health,200,ok,,no,
    login,login,POST /api/auth/login,200,access_token,,no,
    me,http,GET /api/me,200,email,,yes,
    db,cmd,podman exec db pg_isready -U app,0,accepting connections,,,
    logs,cmd,podman logs --since 10m app,0,,ERROR|panic|Traceback,,

  kind http   target "METHOD path-or-url"; status is the expected code; body is a JSON string
  kind login  like http, but the body is the credentials file; keeps the token and cookies for
              every later check with auth=yes
  kind cmd    target is a command (no shell); status is the expected exit code
  contains    every |-separated part must appear in the response or output
  reject      no |-separated part may appear

TLS is verified (a self-signed or expired certificate fails the check). Credentials and tokens are
never printed. Exit 1 when any check fails or the spec is invalid.

Run:
  uv run --no-project python <this-script> smoke.toon [--dry-run] [--only name,name]   (spec inside the working dir)
  uv run --no-project python smoke.py --selftest
"""
import csv
import http.cookiejar
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HEAD = re.compile(r"^(\w[\w-]*)(?:\[(\d+)\])?(?:\{([^}]*)\})?:\s?(.*)$")
FIELDS = ["name", "kind", "target", "status", "contains", "reject", "auth", "body"]
KINDS = {"http", "login", "cmd"}


def scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return v[1:-1].replace('\\"', '"')
    return v


def row(line):
    return list(next(csv.reader([line.strip()], skipinitialspace=True)))


def read_rows(lines, i, names):
    rows = []
    while i < len(lines) and lines[i].startswith("  "):
        rows.append(dict(zip(names, row(lines[i]))))
        i += 1
    return rows, i


def load_toon(text):
    out, lines, i = {}, text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.startswith(" "):
            continue
        m = HEAD.match(line)
        if not m:
            raise ValueError(f"line {i}: not TOON: {line!r}")
        key, n, cols, rest = m.groups()
        if not cols:
            out[key] = scalar(rest)
            continue
        rows, i = read_rows(lines, i, [c.strip() for c in cols.split(",")])
        if len(rows) != int(n):
            raise ValueError(f"{key}: declared {n} rows, found {len(rows)}")
        out[key] = rows
    return out


def check_errors(c):
    name = c.get("name", "")
    errors = []
    if c.get("kind") not in KINDS:
        errors.append(f"{name}: kind must be one of {sorted(KINDS)}")
    if c.get("kind") in ("http", "login") and len((c.get("target") or "").split(None, 1)) != 2:
        errors.append(f"{name}: target must be 'METHOD path'")
    if c.get("status") and not str(c["status"]).isdigit():
        errors.append(f"{name}: status must be a number")
    return errors


def order_errors(checks):
    errors, seen, logged_in = [], set(), False
    for c in checks:
        name = c.get("name", "")
        if name in seen:
            errors.append(f"{name}: duplicate name")
        seen.add(name)
        if c.get("auth") == "yes" and not logged_in:
            errors.append(f"{name}: auth=yes needs a login check before it")
        logged_in = logged_in or c.get("kind") == "login"
    return errors


def validate(spec):
    checks = spec.get("checks") or []
    errors = [] if checks else ["no checks"]
    for c in checks:
        errors += check_errors(c)
    errors += order_errors(checks)
    if any(c.get("kind") == "login" for c in checks) and not spec.get("credentials"):
        errors.append("a login check needs credentials: <file>")
    return errors


def parts(value):
    return [p for p in (value or "").split("|") if p]


def judge(check, code, text):
    want = int(check.get("status") or (0 if check["kind"] == "cmd" else 200))
    problems = []
    if code != want:
        problems.append(f"got {code}, want {want}")
    problems += [f"missing {p!r}" for p in parts(check.get("contains")) if p not in text]
    problems += [f"found {p!r}" for p in parts(check.get("reject")) if p in text]
    return problems


def read_credentials(path):
    path = Path(os.path.expanduser(path))
    if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise PermissionError(f"{path} is readable by others: chmod 600 it")
    return path.read_bytes()


class Session:
    def __init__(self, spec):
        self.base = (spec.get("base") or "").rstrip("/")
        self.timeout = float(spec.get("timeout") or 10)
        self.credentials = spec.get("credentials")
        self.token_field = spec.get("token_field") or ""
        self.token = None
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def url(self, target):
        return self.base + target if target.startswith("/") else target

    def http(self, check):
        method, target = check["target"].split(None, 1)
        if check["kind"] == "login":
            data = read_credentials(self.credentials)
        else:
            data = check["body"].encode() if check.get("body") else None
        req = urllib.request.Request(self.url(target), data=data, method=method.upper())
        req.add_header("Accept", "application/json, text/html;q=0.9, */*;q=0.1")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if check.get("auth") == "yes" and self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                code, text = resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            code, text = e.code, e.read().decode("utf-8", "replace")
        if check["kind"] == "login" and code < 400 and self.token_field:
            try:
                self.token = json.loads(text).get(self.token_field)
            except (ValueError, AttributeError):
                self.token = None
            if not self.token:
                return code, text, [f"no {self.token_field!r} in the login response"]
        return code, text, []

    def cmd(self, check):
        proc = subprocess.run(shlex.split(check["target"]), capture_output=True, text=True, timeout=self.timeout * 6)
        return proc.returncode, proc.stdout + proc.stderr, []

    def run(self, check):
        start = time.monotonic()
        try:
            code, text, extra = (self.cmd if check["kind"] == "cmd" else self.http)(check)
            problems = extra + judge(check, code, text)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            problems = [type(e).__name__ + ": " + str(getattr(e, "reason", e))]
        ms = int((time.monotonic() - start) * 1000)
        return ("PASS" if not problems else "FAIL"), "; ".join(problems), ms


def table(results):
    lines = ["| check | kind | result | ms | detail |", "|---|---|---|---|---|"]
    lines += [f"| {c['name']} | {c['kind']} | {r} | {ms} | {d} |" for c, r, d, ms in results]
    return "\n".join(lines)


def smoke(spec, only=None, dry_run=False):
    errors = validate(spec)
    if errors:
        return 1, "invalid spec:\n" + "\n".join(f"- {e}" for e in errors)
    checks = [c for c in spec["checks"] if not only or c["name"] in only or c["kind"] == "login"]
    if dry_run:
        return 0, "\n".join(f"{c['name']}: {c['kind']} {c['target']}" for c in checks)
    session = Session(spec)
    results = [(c, *session.run(c)) for c in checks]
    failed = sum(1 for _, r, _, _ in results if r == "FAIL")
    summary = f"\n{len(results) - failed}/{len(results)} passed"
    return (1 if failed else 0), table(results) + summary


def selftest():
    import tempfile
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class App(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            self.server.last_log = fmt % args

        def reply(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                return self.reply(200, {"status": "ok"})
            if self.path == "/api/me":
                if self.headers.get("Authorization") == "Bearer t0k":
                    return self.reply(200, {"email": "tester@example.test"})
                return self.reply(401, {"error": "unauthorized"})
            if self.path == "/api/broken":
                return self.reply(500, {"error": "db down"})
            self.reply(404, {})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/api/auth/login" and body == {"user": "smoke", "password": "x"}:
                return self.reply(200, {"access_token": "t0k"})
            self.reply(401, {"error": "bad login"})

    server = HTTPServer(("127.0.0.1", 0), App)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    py = shlex.quote(sys.executable)
    with tempfile.TemporaryDirectory() as d:
        wrong_cred = Path(d) / "wrong.json"
        cred = Path(d) / "cred.json"
        cred.write_text(json.dumps({"user": "smoke", "password": "x"}), encoding="utf-8")
        cred.chmod(0o600)
        (Path(d) / "ok.py").write_text("print('accepting connections')\n", encoding="utf-8")
        (Path(d) / "err.py").write_text("print('ERROR boom')\n", encoding="utf-8")
        spec_text = f"""base: {base}
credentials: {cred}
token_field: access_token
timeout: 5
checks[6]{{name,kind,target,status,contains,reject,auth,body}}:
  health,http,GET /health,200,ok,,no,
  login,login,POST /api/auth/login,200,access_token,,no,
  me,http,GET /api/me,200,email,,yes,
  anon,http,GET /api/me,401,,,no,
  db,cmd,{py} {d}/ok.py,0,accepting connections,,,
  logs,cmd,{py} {d}/ok.py,0,,ERROR|Traceback,,
"""
        spec = load_toon(spec_text)
        code, out = smoke(spec)
        assert code == 0, out
        assert "6/6 passed" in out and "t0k" not in out and "password" not in out, out

        bad = dict(spec, checks=[dict(c) for c in spec["checks"]])
        bad["checks"][2]["target"] = "GET /api/broken"
        bad["checks"][5]["target"] = f"{py} {d}/err.py"
        code, out = smoke(bad)
        assert code == 1 and "got 500, want 200" in out and "found 'ERROR'" in out, out

        wrong = dict(spec, credentials=str(wrong_cred))
        wrong_cred.write_text(json.dumps({"user": "smoke", "password": "no"}), encoding="utf-8")
        wrong_cred.chmod(0o600)
        code, out = smoke(wrong, only={"me"})
        assert code == 1 and "| login | login | FAIL" in out and "| me | http | FAIL" in out, out

        if os.name == "posix":
            cred.chmod(0o644)
            code, out = smoke(spec, only={"health"})
            assert code == 1 and "chmod 600" in out, out
            cred.chmod(0o600)

        down = dict(spec, base="http://127.0.0.1:9")
        code, out = smoke(down, only={"health"})
        assert code == 1 and "| health | http | FAIL" in out, out

        assert validate({"checks": [{"name": "me", "kind": "http", "target": "GET /me", "auth": "yes"}]}) == \
            ["me: auth=yes needs a login check before it"]
        assert "a login check needs credentials: <file>" in validate({"checks": [{"name": "l", "kind": "login", "target": "POST /l"}]})
        assert smoke(spec, dry_run=True)[1].startswith("health: http GET /health")
        assert inside_cwd("/") in (None, Path("/")) and inside_cwd(".") == Path.cwd().resolve()
    server.shutdown()
    print("selftest ok")


def inside_cwd(path):
    base = Path.cwd().resolve()
    full = Path(path).resolve()
    return full if full.is_relative_to(base) else None


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    if "--help" in argv or "-h" in argv or not argv:
        print(__doc__)
        return 0
    path = inside_cwd(argv[0])
    if path is None:
        print("the spec must be inside the working directory: run from the folder that holds smoke.toon", file=sys.stderr)
        return 1
    only = None
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    try:
        spec = load_toon(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"cannot read {path}: {e}", file=sys.stderr)
        return 1
    code, out = smoke(spec, only=only, dry_run="--dry-run" in argv)
    print(out)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
