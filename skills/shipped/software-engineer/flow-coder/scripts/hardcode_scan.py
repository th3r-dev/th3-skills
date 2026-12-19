#!/usr/bin/env python3
"""Report values in code that belong to an environment, not to the code: IPs, URLs, home paths, emails, inline secrets, threshold literals.

    uv run --no-project python hardcode_scan.py FILE...         scan whole files
    uv run --no-project python hardcode_scan.py --diff dev      scan only lines added since dev
    uv run --no-project python hardcode_scan.py --allow 'api\\.github\\.com' FILE...
    uv run --no-project python hardcode_scan.py --selftest

Test and spec files (tests/, test_*.py, *_test.py, *.spec.*, *.test.*) skip the threshold rule: an
expected value such as `status == 302` is the assertion, not a tuning knob. Every other rule still applies.
Exit 1 when anything is found.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

RULES = {
    "ip": re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"),
    "url": re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s'\"<>)]+", re.I),
    "home-path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\\\?Users\\)[^\s'\"]+"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "secret": re.compile(r"(?i)\b(?:password|passwd|secret|token|api_?key)\b\s*[:=]\s*['\"][^'\"]{4,}['\"]"),
    "threshold": re.compile(r"(?:[<>]=?|[=!]=)\s*-?(\d+(?:\.\d+)?)\b"),
}
TRIVIAL = {"0", "1", "2", "0.0", "1.0", "0.5"}
TEST_DIRS = {"test", "tests", "__tests__", "spec"}
TEST_NAME = re.compile(r"^test_.*\.py$|_test\.\w+$|\.(?:spec|test)\.\w+$")
LOCAL = re.compile(r"^(?:127\.0\.0\.1|0\.0\.0\.0)$|://(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?:[:/]|$)")


def is_test_file(path):
    *dirs, name = str(path).replace("\\", "/").split("/")
    return bool(TEST_DIRS.intersection(dirs) or TEST_NAME.search(name))


def scan_line(line, allow, test_file=False):
    hits = []
    for kind, rule in RULES.items():
        if test_file and kind == "threshold":
            continue
        for m in rule.finditer(line):
            value = m.group(0)
            if kind == "threshold" and m.group(1) in TRIVIAL:
                continue
            if LOCAL.search(value) or any(a.search(value) for a in allow):
                continue
            hits.append((kind, value))
    return hits


def added_lines(base):
    out = subprocess.run(["git", "diff", "-U0", f"{base}...HEAD"], capture_output=True, text=True, check=True).stdout
    path, num = None, 0
    for line in out.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            num = int(re.search(r"\+(\d+)", line).group(1))
        elif path and line.startswith("+"):
            yield path, num, line[1:]
            num += 1


def file_lines(paths):
    for p in paths:
        for num, line in enumerate(Path(p).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            yield p, num, line


def scan(lines, allow):
    return [(p, n, kind, value) for p, n, line in lines
            for kind, value in scan_line(line, allow, is_test_file(p))]


def selftest():
    bad = [
        ('HOST = "192.0.2.10"', "ip"),
        ('requests.get("https://api.example.test/v1")', "url"),
        ('open("/Users/someone/data.csv")', "home-path"),
        ('to = "ops@example.test"', "email"),
        ('api_key = "abcd1234"', "secret"),
        ("mask = hsv[..., 1] > 150", "threshold"),
    ]
    for line, kind in bad:
        assert [k for k, _ in scan_line(line, [])] == [kind], (line, scan_line(line, []))
    clean = ['host = args.host', 'url = os.environ["API_URL"]', 'bind("127.0.0.1", port)',
             'base = "http://localhost:8080"', 'version = "1.2.3"', 'ratio = 0.5',
             "if len(rows) > 1:", "mask = hsv[..., 1] > cfg.sat_min"]
    for line in clean:
        assert scan_line(line, []) == [], (line, scan_line(line, []))
    assert scan_line('BASE = "https://api.github.com"', [re.compile(r"api\.github\.com")]) == []
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--diff", metavar="BASE")
    ap.add_argument("--allow", action="append", default=[], metavar="REGEX")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.files and not a.diff:
        ap.error("give files or --diff BASE")
    allow = [re.compile(x) for x in a.allow]
    found = scan(added_lines(a.diff) if a.diff else file_lines(a.files), allow)
    for p, n, kind, value in found:
        print(f"{p}:{n}: {kind}: {value}")
    print(f"{len(found)} hardcoded value(s)")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
