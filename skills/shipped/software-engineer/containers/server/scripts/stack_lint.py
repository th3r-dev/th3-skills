#!/usr/bin/env python3
"""Static lint of a container stack that runs on one server.

Run: python stack_lint.py <file|dir|-> [...] [--json] [--selftest]
Inputs: Podman Quadlet .container files (a directory means every .container in it), and resolved
Compose JSON from `docker compose config --format json` or `podman compose config --format json`
(a .json file, or `-` for stdin). Both are parsed into one service model; every rule runs on it.
Exit 1 when any HIGH finding is reported.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

SECRET = re.compile(r"(PASS(WORD)?|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY|ACCESS_?KEY|CREDENTIALS?)", re.I)
SOCKETS = ("docker.sock", "podman.sock")
EDGE_IMAGES = ("caddy", "traefik", "nginx", "haproxy")
WILDCARD = {"", "0.0.0.0", "::", "[::]", "*"}
ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}


def service(name, source, kind):
    return {"name": name, "source": source, "kind": kind, "image": "", "ports": [], "mounts": [], "env": {},
            "privileged": False, "memory": None, "restart": None, "install": True, "healthcheck": False,
            "log_rotated": True, "autoupdate": None, "notify": None}


def parse_unit(text):
    sections, current = {}, None
    joined = re.sub(r"\\\s*\n", " ", text)
    for raw in joined.splitlines():
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            current = sections.setdefault(line[1:-1], {})
            continue
        if current is None or "=" not in line:
            continue
        key, _, value = line.partition("=")
        current.setdefault(key.strip(), []).append(value.strip())
    return sections


def parse_publish(spec):
    spec = spec.split("/", 1)[0]
    if spec.startswith("["):
        ip, _, rest = spec[1:].partition("]")
        parts = rest.lstrip(":").split(":")
        return {"host_ip": ip, "host_port": parts[0] if len(parts) > 1 else "", "target": parts[-1]}
    parts = spec.split(":")
    if len(parts) == 1:
        return {"host_ip": "", "host_port": "", "target": parts[0]}
    if len(parts) == 2:
        return {"host_ip": "", "host_port": parts[0], "target": parts[1]}
    return {"host_ip": ":".join(parts[:-2]), "host_port": parts[-2], "target": parts[-1]}


def env_pairs(values):
    env = {}
    for value in values:
        for item in shlex.split(value):
            key, _, val = item.partition("=")
            env[key] = val
    return env


def from_quadlet(text, source):
    unit = parse_unit(text)
    ctr, svc, install = unit.get("Container", {}), unit.get("Service", {}), unit.get("Install", {})
    one = lambda sec, key: (sec.get(key) or [None])[-1]
    s = service(one(ctr, "ContainerName") or Path(source).stem, source, "quadlet")
    s["image"] = one(ctr, "Image") or ""
    s["ports"] = [parse_publish(p) for p in ctr.get("PublishPort", [])]
    s["mounts"] = [v.split(":", 1)[0] for v in ctr.get("Volume", [])]
    s["env"] = env_pairs(ctr.get("Environment", []))
    args = " ".join(ctr.get("PodmanArgs", []))
    s["privileged"] = "--privileged" in args
    mem = re.search(r"--memory[= ](\S+)", args)
    s["memory"] = one(ctr, "Memory") or one(svc, "MemoryMax") or (mem.group(1) if mem else None)
    s["restart"] = one(svc, "Restart")
    s["install"] = bool(install.get("WantedBy") or install.get("RequiredBy"))
    s["healthcheck"] = bool(one(ctr, "HealthCmd")) and one(ctr, "HealthCmd") != "none"
    s["autoupdate"] = one(ctr, "AutoUpdate")
    s["notify"] = one(ctr, "Notify")
    return s


def from_compose(data, source):
    found = []
    for name, spec in (data.get("services") or {}).items():
        s = service(name, source, "compose")
        s["image"] = spec.get("image") or ""
        for p in spec.get("ports") or []:
            if isinstance(p, dict):
                s["ports"].append({"host_ip": p.get("host_ip") or "", "host_port": str(p.get("published") or ""),
                                   "target": str(p.get("target") or "")})
            else:
                s["ports"].append(parse_publish(str(p)))
        for v in spec.get("volumes") or []:
            s["mounts"].append(v.get("source") or "" if isinstance(v, dict) else str(v).split(":", 1)[0])
        env = spec.get("environment") or {}
        s["env"] = env if isinstance(env, dict) else dict(e.partition("=")[::2] for e in env)
        s["privileged"] = bool(spec.get("privileged"))
        limits = ((spec.get("deploy") or {}).get("resources") or {}).get("limits") or {}
        s["memory"] = limits.get("memory") or spec.get("mem_limit")
        s["restart"] = spec.get("restart") or ((spec.get("deploy") or {}).get("restart_policy") or {}).get("condition")
        hc = spec.get("healthcheck") or {}
        s["healthcheck"] = bool(hc.get("test")) and not hc.get("disable") and hc.get("test") != ["NONE"]
        log = spec.get("logging") or {}
        driver = log.get("driver") or "json-file"
        s["log_rotated"] = driver not in ("json-file", "local") or bool((log.get("options") or {}).get("max-size"))
        s["autoupdate"] = (spec.get("labels") or {}).get("io.containers.autoupdate")
        found.append(s)
    return found


def image_floats(image):
    if not image or image.endswith(".image") or "@sha256:" in image:
        return False
    name = image.rsplit("/", 1)[-1]
    return ":" not in name or name.endswith(":latest")


def lint(services):
    found = []
    for s in services:
        add = lambda sev, rule, msg: found.append({"severity": sev, "where": f"{s['source']}:{s['name']}",
                                                    "rule": rule, "message": msg})
        if s["privileged"]:
            add("HIGH", "privileged", "privileged container; grant the one capability it needs instead")
        for m in s["mounts"]:
            if m.endswith(SOCKETS):
                add("HIGH", "runtime-socket", f"{m} mounted; that is root on the host. Use a socket proxy or drop it")
        for key, val in s["env"].items():
            if SECRET.search(key) and not key.upper().endswith("_FILE") and str(val):
                add("HIGH", "secret-in-env", f"{key} set in plain env; use a secret file (Secret= / secrets:) and {key}_FILE")
        edge = any(e in s["image"].lower() for e in EDGE_IMAGES)
        for p in s["ports"]:
            if p["host_ip"] in WILDCARD and not (edge and p["host_port"] in ("80", "443")):
                shown = p["host_port"] or "random"
                add("MEDIUM", "port-all-interfaces",
                    f"publishes {shown}->{p['target']} on every interface; it bypasses ufw. Bind 127.0.0.1 behind the proxy")
        if image_floats(s["image"]):
            add("MEDIUM", "image-unpinned", f"{s['image'] or 'no image'} floats; pin a version tag (and a digest for prod)")
        if not s["restart"] or s["restart"] == "no":
            add("MEDIUM", "no-restart", "no restart policy; it stays down after a crash. Compose: unless-stopped, Quadlet: [Service] Restart=always")
        if not s["install"]:
            add("MEDIUM", "no-install", "no [Install] WantedBy=; it will not start at boot (default.target rootless, multi-user.target rootful)")
        if not s["memory"]:
            add("MEDIUM", "no-memory-limit", "no memory limit; one leak takes the host down. Compose deploy.resources.limits.memory, Quadlet [Service] MemoryMax=")
        if not s["healthcheck"]:
            add("LOW", "no-healthcheck", "no healthcheck in the stack file (fine if the image defines HEALTHCHECK); depends_on and rollback need one")
        if not s["log_rotated"]:
            add("LOW", "no-log-rotation", "json-file logs without max-size grow until the disk fills; set max-size and max-file (or daemon.json log-opts)")
        if s["kind"] == "quadlet":
            if s["autoupdate"] and not (s["notify"] == "healthy" and s["healthcheck"]):
                add("LOW", "autoupdate-no-rollback", "AutoUpdate without Notify=healthy and HealthCmd; a bad image is not rolled back")
            if not s["autoupdate"]:
                add("INFO", "no-autoupdate", "no AutoUpdate=; fine when Renovate PRs or a manual pull update it")
    return sorted(found, key=lambda f: (ORDER[f["severity"]], f["where"], f["rule"]))


def inside_cwd(path):
    base = os.path.realpath(os.getcwd())
    full = os.path.realpath(path)
    if full != base and not full.startswith(base + os.sep):
        raise SystemExit(f"{path}: outside the current directory ({base}); run from a folder that contains it")
    return full


def load(arg, stdin=None):
    if arg == "-":
        return from_compose(json.loads((stdin or sys.stdin).read()), "stdin")
    path = Path(inside_cwd(arg))
    if path.is_dir():
        return [s for f in sorted(path.glob("*.container")) for s in load(str(f))]
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".container":
        return [from_quadlet(text, path.name)]
    if path.suffix == ".json":
        return from_compose(json.loads(text), path.name)
    raise SystemExit(f"{arg}: expected a .container file, a directory, a .json Compose config or -")


SELFTEST_BAD_QUADLET = """[Container]
Image=docker.io/library/redis
PublishPort=6379:6379
PublishPort=[::]:8080:80
Volume=/run/podman/podman.sock:/run/podman/podman.sock
Volume=data:/data
Environment=API_KEY=abc "GREETING=hello world"
PodmanArgs=--privileged
AutoUpdate=registry
"""

SELFTEST_GOOD_QUADLET = """[Unit]
Description=web
[Container]
Image=docker.io/library/caddy:2.10-alpine
PublishPort=80:80
PublishPort=443:443
PublishPort=127.0.0.1:2019:2019
HealthCmd=wget -qO- http://127.0.0.1:2019/config/
Notify=healthy
AutoUpdate=registry
[Service]
Restart=always
MemoryMax=256M
[Install]
WantedBy=default.target
"""

SELFTEST_BAD_COMPOSE = {"services": {"db": {
    "image": "postgres:latest",
    "ports": [{"mode": "ingress", "target": 5432, "published": "5432", "protocol": "tcp"}],
    "environment": {"POSTGRES_PASSWORD": "hunter2"},
    "volumes": [{"type": "bind", "source": "/var/run/docker.sock", "target": "/var/run/docker.sock"}],
    "privileged": True}}}

SELFTEST_GOOD_COMPOSE = {"services": {"db": {
    "image": "docker.io/library/postgres:17.6-alpine",
    "ports": [{"mode": "ingress", "host_ip": "127.0.0.1", "target": 5432, "published": "5432", "protocol": "tcp"}],
    "environment": {"POSTGRES_PASSWORD_FILE": "/run/secrets/db_password"},
    "restart": "unless-stopped",
    "deploy": {"resources": {"limits": {"memory": "536870912"}}},
    "healthcheck": {"test": ["CMD-SHELL", "pg_isready"]},
    "logging": {"driver": "json-file", "options": {"max-size": "10m", "max-file": "3"}}}}}


def selftest():
    rules = {f["rule"] for f in lint([from_quadlet(SELFTEST_BAD_QUADLET, "bad.container")])}
    assert rules == {"privileged", "runtime-socket", "secret-in-env", "port-all-interfaces", "image-unpinned",
                     "no-restart", "no-install", "no-memory-limit", "no-healthcheck", "autoupdate-no-rollback"}, rules
    bad_ports = [f for f in lint([from_quadlet(SELFTEST_BAD_QUADLET, "b")]) if f["rule"] == "port-all-interfaces"]
    assert len(bad_ports) == 2, bad_ports
    assert lint([from_quadlet(SELFTEST_GOOD_QUADLET, "web.container")]) == []
    rules = {f["rule"] for f in lint(from_compose(SELFTEST_BAD_COMPOSE, "bad.json"))}
    assert rules == {"privileged", "runtime-socket", "secret-in-env", "port-all-interfaces", "image-unpinned",
                     "no-restart", "no-memory-limit", "no-healthcheck", "no-log-rotation"}, rules
    assert lint(from_compose(SELFTEST_GOOD_COMPOSE, "good.json")) == []
    assert parse_publish("[::1]:8080:80/tcp") == {"host_ip": "::1", "host_port": "8080", "target": "80"}
    assert parse_publish("80") == {"host_ip": "", "host_port": "", "target": "80"}
    assert env_pairs(['A=1 "B=two words"']) == {"A": "1", "B": "two words"}
    print("selftest ok")


def main(argv, stdin=None):
    if "--selftest" in argv:
        selftest()
        return 0
    files = [a for a in argv if a == "-" or not a.startswith("--")]
    if not files:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    rows = lint([s for f in files for s in load(f, stdin)])
    if "--json" in argv:
        print(json.dumps(rows, indent=2))
    else:
        print(f"{len(rows)} finding(s)")
        for r in rows:
            print(f"  {r['severity']:<6} {r['where']:<28} {r['rule']:<22} {r['message']}")
    return 1 if any(r["severity"] == "HIGH" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
