#!/usr/bin/env python3
"""Read-only hardening audit of one Linux server (Debian/Ubuntu or RHEL-family).

    server_audit.py --print-collector | ssh admin@host sh > host.bundle   # collect on the server, no python needed there
    server_audit.py --collect > host.bundle                               # collect on this machine
    server_audit.py host.bundle [--allow-port 8443 ...] [--json]          # audit a bundle (- = stdin)
    server_audit.py --selftest

The collector is a POSIX sh script that runs only the read-only commands in ALLOWLIST (root ones via
`sudo -n`, so it never prompts) and prints a text bundle of `=== begin <id>` / `=== end <id> <rc>`
sections. Exit 1 on any HIGH finding; 2 when a check that can raise HIGH could not be read (UNKNOWN),
so an unreadable host is never reported clean; 0 otherwise.
"""
import json
import re
import subprocess
import sys

ALLOWLIST = [
    ("os", False, ["cat", "/etc/os-release"]),
    ("sshd", True, ["sshd", "-T"]),
    ("ufw", True, ["ufw", "status"]),
    ("firewalld", False, ["firewall-cmd", "--state"]),
    ("nft", True, ["nft", "list", "ruleset"]),
    ("ss", False, ["ss", "-H", "-tln"]),
    ("apt_periodic", False, ["apt-config", "dump", "APT::Periodic::Unattended-Upgrade"]),
    ("apt_uu_pkg", False, ["dpkg-query", "-W", "-f=${Status}", "unattended-upgrades"]),
    ("dnf_automatic", False, ["systemctl", "is-active", "dnf-automatic-install.timer", "dnf-automatic.timer",
                              "dnf5-automatic.timer"]),
    ("dnf_conf", False, ["cat", "/etc/dnf/automatic.conf"]),
    ("timesync", False, ["timedatectl", "show", "-p", "NTP", "-p", "NTPSynchronized"]),
    ("timesvc", False, ["systemctl", "is-active", "systemd-timesyncd", "chronyd", "chrony"]),
    ("reboot_deb", False, ["test", "-e", "/run/reboot-required"]),
    ("reboot_rpm", False, ["needs-restarting", "-r"]),
    ("fail2ban", False, ["systemctl", "is-active", "fail2ban"]),
    ("df", False, ["df", "-P"]),
]
HIGH_CLASS = {"ssh", "firewall"}
ORDER = {"HIGH": 0, "UNKNOWN": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
DEFAULT_PORTS = {22, 80, 443}
WILDCARD = {"0.0.0.0", "*", "[::]", "::"}
PSEUDO_FS = ("tmpfs", "devtmpfs", "overlay", "squashfs", "efivarfs", "none", "shm")

FIX = {
    "ssh-password-auth": "PasswordAuthentication no in /etc/ssh/sshd_config.d/10-hardening.conf, then sshd -t && systemctl reload ssh",
    "ssh-root-login": "PermitRootLogin no (log in as the sudo user), then sshd -t && systemctl reload ssh",
    "no-firewall": "ufw default deny incoming && ufw allow OpenSSH && ufw enable (RHEL: systemctl enable --now firewalld)",
    "port-exposed": "bind it to 127.0.0.1 behind the proxy, or close it; add --allow-port only if it must be public",
    "auto-updates-off": "Debian/Ubuntu: apt install unattended-upgrades && dpkg-reconfigure -plow unattended-upgrades; RHEL 8/9: dnf install dnf-automatic && systemctl enable --now dnf-automatic-install.timer; dnf5 (Fedora 41+, RHEL 10): apply_updates = yes in /etc/dnf/automatic.conf && systemctl enable --now dnf5-automatic.timer",
    "time-sync-off": "timedatectl set-ntp true (systemd-timesyncd or chrony)",
    "reboot-pending": "schedule a reboot so the new kernel and libraries are live",
    "fail2ban-inactive": "apt/dnf install fail2ban && systemctl enable --now fail2ban (sshd jail)",
    "disk-full": "find what grows (du -xh --max-depth=1 /), rotate logs, prune images",
}


def collector_script():
    lines = ["#!/bin/sh", "PATH=\"$PATH:/usr/sbin:/sbin\"", "export LC_ALL=C",
             "run() {", "  name=$1; root=$2; shift 2", "  printf '=== begin %s\\n' \"$name\"",
             "  if ! command -v \"$1\" >/dev/null 2>&1; then rc=127",
             "  elif [ \"$root\" = 1 ] && [ \"$(id -u)\" != 0 ]; then",
             "    if command -v sudo >/dev/null 2>&1; then sudo -n \"$@\" 2>&1; rc=$?",
             "    else echo 'sudo: not available, cannot run as root'; rc=126; fi",
             "  else \"$@\" 2>&1; rc=$?; fi",
             "  printf '\\n=== end %s %s\\n' \"$name\" \"$rc\"", "}"]
    for name, root, argv in ALLOWLIST:
        quoted = " ".join("'" + a.replace("'", "'\\''") + "'" for a in argv)
        lines.append(f"run {name} {int(root)} {quoted}")
    return "\n".join(lines) + "\n"


def parse_bundle(text):
    bundle, name, buf = {}, None, []
    for line in text.splitlines():
        begin = re.match(r"^=== begin (\S+)$", line)
        end = re.match(r"^=== end (\S+) (\d+)$", line)
        if begin:
            name, buf = begin.group(1), []
        elif end and name == end.group(1):
            bundle[name] = {"rc": int(end.group(2)), "out": "\n".join(buf).strip("\n")}
            name = None
        elif name:
            buf.append(line)
    return bundle


def entry(bundle, name):
    return bundle.get(name) or {"rc": None, "out": ""}


def absent(e):
    return e["rc"] == 127


def first_line(e):
    lines = [x for x in e["out"].splitlines() if x.strip()]
    return lines[0].strip()[:120] if lines else f"exit {e['rc']}"


def sshd_options(out):
    opts = {}
    for line in out.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and re.fullmatch(r"[a-z0-9]+", parts[0]):
            opts.setdefault(parts[0], parts[1].strip().lower())
    return opts


def nft_chains(out):
    body = None
    for line in out.splitlines():
        text = line.strip()
        if text.startswith("chain ") and text.endswith("{"):
            body = []
        elif text == "}" and body is not None:
            yield body
            body = None
        elif body is not None:
            body.append(text)


def nft_input_filters(out):
    for body in nft_chains(out):
        hooks = [line for line in body if line.startswith("type ")]
        if not any("hook input" in line for line in hooks):
            continue
        if any("policy drop;" in line for line in hooks):
            return True
        if any({"drop", "reject"} & set(line.replace(";", " ").split()) for line in body if not line.startswith("type ")):
            return True
    return False


def listeners(out):
    found = []
    for line in out.splitlines():
        cols = line.split()
        if len(cols) < 4 or cols[0] != "LISTEN":
            continue
        addr, _, port = cols[3].rpartition(":")
        if port.isdigit():
            found.append((addr.split("%", 1)[0], int(port)))
    return found


def finding(sev, rule, msg):
    return {"severity": sev, "rule": rule, "message": msg, "fix": FIX.get(rule, "")}


def unknown(check, msg):
    return {"severity": "UNKNOWN", "rule": f"{check}-unreadable", "message": msg,
            "fix": "re-run the collector as root, or allow sudo -n for this command", "check": check}


def check_ssh(bundle, _ports):
    sshd = entry(bundle, "sshd")
    if absent(sshd):
        return [finding("INFO", "no-sshd", "sshd not installed; nothing listens for ssh")]
    opts = sshd_options(sshd["out"]) if sshd["rc"] == 0 else {}
    if "passwordauthentication" not in opts:
        return [unknown("ssh", f"sshd -T gave no effective config: {first_line(sshd)}")]
    rows = []
    if opts.get("passwordauthentication") == "yes":
        rows.append(finding("HIGH", "ssh-password-auth", "sshd accepts passwords; brute force is one guess away"))
    if opts.get("permitrootlogin") == "yes":
        rows.append(finding("HIGH", "ssh-root-login", "root can log in over ssh with a password"))
    return rows


def check_firewall(bundle, _ports):
    ufw, fwd, nft = entry(bundle, "ufw"), entry(bundle, "firewalld"), entry(bundle, "nft")
    state = fwd["out"].strip()
    if "Status: active" in ufw["out"] or state == "running" or (nft["rc"] == 0 and nft_input_filters(nft["out"])):
        return []
    readable = (absent(ufw) or "Status:" in ufw["out"]) and (absent(fwd) or state in ("running", "not running")) and (
        absent(nft) or nft["rc"] == 0)
    if readable:
        return [finding("HIGH", "no-firewall", "no host firewall: ufw inactive, firewalld not running, no nft input filter")]
    return [unknown("firewall", f"firewall state could not be read: {first_line(nft if nft['rc'] else ufw)}")]


def check_ports(bundle, ports):
    ss = entry(bundle, "ss")
    if ss["rc"] != 0:
        return [unknown("ports", f"ss -H -tln could not run: {first_line(ss)}")]
    allowed = DEFAULT_PORTS | set(ports)
    exposed = sorted({p for a, p in listeners(ss["out"]) if a in WILDCARD and p not in allowed})
    return [finding("MEDIUM", "port-exposed", f"TCP {port} listens on every interface") for port in exposed]


def check_updates(bundle, _ports):
    apt_on = '"1"' in entry(bundle, "apt_periodic")["out"] and "install ok installed" in entry(bundle, "apt_uu_pkg")["out"]
    timers = [line.strip() for line in entry(bundle, "dnf_automatic")["out"].splitlines()]
    conf = [line.replace(" ", "").lower() for line in entry(bundle, "dnf_conf")["out"].splitlines()]
    applies = any(line in ("apply_updates=yes", "apply_updates=true", "apply_updates=1") for line in conf)
    dnf_on = timers[:1] == ["active"] or ("active" in timers[1:] and applies)
    return [] if apt_on or dnf_on else [finding("MEDIUM", "auto-updates-off", "automatic security updates are off")]


def check_time(bundle, _ports):
    ts, svc = entry(bundle, "timesync"), entry(bundle, "timesvc")
    svc_on = any(line.strip() == "active" for line in svc["out"].splitlines())
    if svc_on or "NTP=yes" in ts["out"]:
        return []
    if ts["rc"] == 0 and "NTP=" in ts["out"]:
        return [finding("MEDIUM", "time-sync-off", "NTP is off; logs, TLS and TOTP drift")]
    if svc["out"].strip() and svc["rc"] not in (None, 127):
        return [finding("MEDIUM", "time-sync-off", "no time sync service is active (timedatectl unreadable)")]
    return [unknown("time", f"timedatectl could not run: {first_line(ts)}")]


def disk_usage(out):
    for line in out.splitlines()[1:]:
        cols = line.split()
        if len(cols) < 6 or not cols[4].endswith("%") or not cols[4][:-1].isdigit():
            continue
        if cols[0] in PSEUDO_FS or cols[5].startswith(("/snap/", "/run", "/dev", "/sys", "/proc")):
            continue
        yield cols[5], int(cols[4][:-1])


def check_ops(bundle, _ports):
    rows = []
    if entry(bundle, "reboot_deb")["rc"] == 0 or entry(bundle, "reboot_rpm")["rc"] == 1:
        rows.append(finding("LOW", "reboot-pending", "updates are waiting for a reboot"))
    if entry(bundle, "fail2ban")["out"].strip() != "active":
        rows.append(finding("LOW", "fail2ban-inactive", "fail2ban is not running"))
    rows += [finding("LOW", "disk-full", f"{mount} is {used}% used") for mount, used in disk_usage(entry(bundle, "df")["out"])
             if used >= 90]
    return rows


CHECKS = (check_ssh, check_firewall, check_ports, check_updates, check_time, check_ops)


def audit(bundle, allow_ports=()):
    found = [row for check in CHECKS for row in check(bundle, allow_ports)]
    return sorted(found, key=lambda f: (ORDER[f["severity"]], f["rule"], f["message"]))


def exit_code(rows):
    if any(r["severity"] == "HIGH" for r in rows):
        return 1
    if any(r["severity"] == "UNKNOWN" and r.get("check") in HIGH_CLASS for r in rows):
        return 2
    return 0


def section(name, rc, out):
    return f"=== begin {name}\n{out}\n=== end {name} {rc}\n"


SELFTEST_BAD = "".join([
    section("sshd", 0, "port 22\npermitrootlogin yes\npasswordauthentication yes"),
    section("ufw", 0, "Status: inactive"),
    section("firewalld", 127, ""),
    section("nft", 0, "table ip filter {\n\tchain DOCKER-USER {\n\t\treturn\n\t}\n\tchain INPUT {\n\t\ttype filter hook input priority filter; policy accept;\n\t}\n}"),
    section("ss", 0, "LISTEN 0 4096 0.0.0.0:22 0.0.0.0:*\nLISTEN 0 244 0.0.0.0:5432 0.0.0.0:*\nLISTEN 0 4096 [::]:6379 [::]:*\nLISTEN 0 4096 127.0.0.53%lo:53 0.0.0.0:*"),
    section("apt_periodic", 0, 'APT::Periodic::Unattended-Upgrade "0";'),
    section("apt_uu_pkg", 1, "dpkg-query: no packages found matching unattended-upgrades"),
    section("dnf_automatic", 127, ""),
    section("timesync", 0, "NTP=no\nNTPSynchronized=no"),
    section("reboot_deb", 0, ""),
    section("fail2ban", 3, "inactive"),
    section("df", 0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/sda1 100 95 5 95% /\ntmpfs 10 10 0 100% /run"),
])

SELFTEST_GOOD = "".join([
    section("sshd", 0, "permitrootlogin no\npasswordauthentication no"),
    section("ufw", 0, "Status: active\n\nTo Action From\n22/tcp ALLOW Anywhere"),
    section("ss", 0, "LISTEN 0 4096 *:22 *:*\nLISTEN 0 4096 127.0.0.1:5432 0.0.0.0:*"),
    section("apt_periodic", 0, 'APT::Periodic::Unattended-Upgrade "1";'),
    section("apt_uu_pkg", 0, "install ok installed"),
    section("timesync", 0, "NTP=yes\nNTPSynchronized=yes"),
    section("reboot_deb", 1, ""),
    section("fail2ban", 0, "active"),
    section("df", 0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/sda1 100 40 60 40% /"),
])


def selftest():
    rows = audit(parse_bundle(SELFTEST_BAD))
    rules = {r["rule"] for r in rows}
    assert rules == {"ssh-password-auth", "ssh-root-login", "no-firewall", "port-exposed", "auto-updates-off",
                     "time-sync-off", "reboot-pending", "fail2ban-inactive", "disk-full"}, rules
    assert sorted(r["message"] for r in rows if r["rule"] == "port-exposed") == [
        "TCP 5432 listens on every interface", "TCP 6379 listens on every interface"]
    assert exit_code(rows) == 1
    good = audit(parse_bundle(SELFTEST_GOOD))
    assert good == [], good
    assert audit(parse_bundle(SELFTEST_BAD), allow_ports=[5432, 6379])[0]["rule"] != "port-exposed"
    locked = audit(parse_bundle(section("sshd", 1, "sudo: a password is required") + section("ufw", 1, "sudo: a password is required")))
    assert exit_code(locked) == 2 and {"ssh-unreadable", "firewall-unreadable"} <= {r["rule"] for r in locked}, locked
    script = collector_script()
    assert script.count("\nrun ") == len(ALLOWLIST)
    out = subprocess.run(["sh", "-n"], input=script, text=True, capture_output=True)
    assert out.returncode == 0, out.stderr
    print("selftest ok")


def parse_args(argv):
    allow, files, args = [], [], iter(argv)
    for a in args:
        if a == "--allow-port":
            allow.append(int(next(args)))
        elif a == "-" or not a.startswith("--"):
            files.append(a)
    return allow, files


def render(rows):
    lines = [f"{len(rows)} finding(s)"]
    for r in rows:
        lines.append(f"  {r['severity']:<8} {r['rule']:<20} {r['message']}")
        if r["fix"]:
            lines.append(f"           fix: {r['fix']}")
    return "\n".join(lines)


def main(argv, stdin=None):
    if "--selftest" in argv:
        selftest()
        return 0
    if "--print-collector" in argv:
        sys.stdout.write(collector_script())
        return 0
    if "--collect" in argv:
        sys.stdout.write(subprocess.run(["sh"], input=collector_script(), text=True, capture_output=True).stdout)
        return 0
    allow, files = parse_args(argv)
    if len(files) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    text = (stdin or sys.stdin).read() if files[0] == "-" else open(files[0], encoding="utf-8").read()
    rows = audit(parse_bundle(text), allow)
    print(json.dumps(rows, indent=2) if "--json" in argv else render(rows))
    return exit_code(rows)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
