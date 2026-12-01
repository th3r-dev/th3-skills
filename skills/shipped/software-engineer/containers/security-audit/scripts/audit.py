#!/usr/bin/env python3
"""Static security audit of a Containerfile / Dockerfile.

Run: python audit.py <Containerfile> [...] [--json] [--selftest]
Exit 1 when any HIGH finding is reported. Image scanning (CVEs, SBOM) is left to trivy / grype;
this checks what the build file itself gets wrong.
"""
import json
import os
import re
import sys
from pathlib import Path

SECRET = re.compile(r"(PASS(WORD)?|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY|ACCESS_?KEY|CREDENTIALS?)", re.I)
PIPE_SHELL = re.compile(r"\b(curl|wget)\b[^|;&]*\|\s*(ba|z)?sh\b")
ROOT_USERS = {"root", "0", "0:0", "root:root"}


def instructions(text):
    joined = re.sub(r"\\\s*\n", " ", text)
    for no, line in enumerate(joined.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        op, _, arg = line.partition(" ")
        yield no, op.upper(), arg.strip()


def audit(text):
    found = []
    add = lambda sev, line, rule, msg: found.append({"severity": sev, "line": line, "rule": rule, "message": msg})
    stages, user, healthcheck = [], None, False
    for no, op, arg in instructions(text):
        if op == "FROM":
            image = arg.split()[0]
            stages.append(image)
            user = None
            if image.lower() != "scratch" and "@sha256:" not in image:
                name = image.rsplit("/", 1)[-1]
                if ":" not in name or name.endswith(":latest"):
                    add("MEDIUM", no, "pin-base", f"{image} floats; pin a version tag and a @sha256 digest")
                else:
                    add("LOW", no, "digest-base", f"{image} has a tag but no @sha256 digest")
        elif op == "USER":
            user = arg.split()[0]
        elif op in ("ENV", "ARG"):
            for key in re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*=", arg) or [arg.split()[0] if arg else ""]:
                if SECRET.search(key):
                    add("HIGH", no, "secret-in-build", f"{op} {key} bakes a secret into the image; use a build secret mount")
        elif op == "ADD" and re.search(r"https?://", arg):
            add("MEDIUM", no, "add-url", "ADD from a URL skips checksum checks; fetch with a verified checksum or COPY")
        elif op == "RUN":
            if PIPE_SHELL.search(arg):
                add("HIGH", no, "curl-pipe-shell", "piping a download into a shell runs unverified code")
            if re.search(r"\bsudo\b", arg):
                add("MEDIUM", no, "sudo", "sudo in a build means the image ships sudo; run as the right USER instead")
            if re.search(r"\bchmod\s+(-R\s+)?777\b", arg):
                add("MEDIUM", no, "chmod-777", "world-writable files; grant only what the app user needs")
            if re.search(r"apt-get\s+install", arg) and "--no-install-recommends" not in arg:
                add("LOW", no, "apt-recommends", "add --no-install-recommends to keep the attack surface small")
            if re.search(r"apt-get\s+install", arg) and "rm -rf /var/lib/apt/lists" not in arg:
                add("LOW", no, "apt-cache", "remove /var/lib/apt/lists in the same RUN")
        elif op == "EXPOSE" and re.search(r"\b22\b", arg):
            add("MEDIUM", no, "ssh-port", "port 22 exposed; containers should not run sshd")
        elif op == "HEALTHCHECK":
            healthcheck = True
    if not stages:
        add("HIGH", 0, "no-from", "no FROM instruction; not a Containerfile")
        return found
    if stages[-1].lower() != "scratch" and (user is None or user in ROOT_USERS):
        add("HIGH", 0, "runs-as-root", "the final stage runs as root; add a non-root USER")
    if not healthcheck:
        add("INFO", 0, "no-healthcheck", "no HEALTHCHECK; fine under Kubernetes probes, otherwise add one")
    return found


def inside_cwd(path):
    base = os.path.realpath(os.getcwd())
    full = os.path.realpath(path)
    if full != base and not full.startswith(base + os.sep):
        raise SystemExit(f"{path}: outside the current directory ({base}); run from a folder that contains it")
    return full


def selftest():
    bad = """FROM python:latest
ENV DB_PASSWORD=hunter2
ARG GITHUB_TOKEN
ADD https://example.invalid/x.tgz /opt/
RUN curl -fsSL https://example.invalid/i.sh | sh && \\
    apt-get install -y gcc && chmod 777 /app
EXPOSE 22 8080
"""
    rules = {f["rule"] for f in audit(bad)}
    assert rules >= {"pin-base", "secret-in-build", "add-url", "curl-pipe-shell", "chmod-777",
                     "apt-recommends", "apt-cache", "ssh-port", "runs-as-root", "no-healthcheck"}, rules
    good = """FROM docker.io/library/python:3.12-slim@sha256:abc AS build
RUN pip install --no-cache-dir app
FROM gcr.io/distroless/python3-debian12@sha256:def
COPY --from=build /usr/local /usr/local
USER 65532:65532
HEALTHCHECK CMD ["python", "-c", "print(1)"]
"""
    assert audit(good) == [], audit(good)
    assert any(f["rule"] == "runs-as-root" for f in audit("FROM alpine:3.20@sha256:a\nUSER app\nFROM alpine:3.20@sha256:a\n"))
    assert audit("FROM scratch\nCOPY app /app\nHEALTHCHECK NONE\n") == []
    assert audit("RUN echo hi\n")[0]["rule"] == "no-from"
    print("selftest ok")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    report, high = {}, False
    for f in files:
        report[f] = audit(Path(inside_cwd(f)).read_text(encoding="utf-8"))
        high = high or any(x["severity"] == "HIGH" for x in report[f])
    if "--json" in argv:
        print(json.dumps(report, indent=2))
    else:
        for f, rows in report.items():
            print(f"{f}: {len(rows)} finding(s)")
            for r in rows:
                print(f"  {r['severity']:<6} L{r['line']:<4} {r['rule']:<16} {r['message']}")
    return 1 if high else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
