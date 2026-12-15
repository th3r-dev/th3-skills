---
name: devops-server-setup
description: Use this skill to bring up a fresh Linux server (a VPS, a cloud VM, a bare-metal box) and harden it before anything runs on it, or to check how an existing server is set up. Covers first access, a non-root sudo user, key-only SSH, updates and automatic security updates, a default-deny firewall, time sync, fail2ban, the container runtime, a reverse proxy with TLS, backups and monitoring, in a fixed order, with a cloud-init template for first boot and a read-only audit that ends in one findings table. Triggers include "set up a server", "new VPS", "harden this server", "secure my VPS", "first steps on a new Ubuntu / Debian / RHEL / Fedora box", "cloud-init", "is this server secure", "server checklist", "ufw / fail2ban / unattended-upgrades", "ตั้ง server ใหม่", "hardening server". Debian/Ubuntu and RHEL-family.
---

# devops: server setup

A fresh server is on the internet before it is safe. Do the steps in order, check each with the
audit, and only then put workloads on it. The container stack on top is the containers `server`
sub-skill; every change to a server someone else already uses goes through [`change`](../change/SKILL.md).

## The order

| # | Step | Done when |
|---|---|---|
| 1 | **Access**: log in with the provider's key; create `admin` with sudo and your `ed25519` key. Prefer the cloud-init template ([`references/cloud-init.yaml`](references/cloud-init.yaml)) so steps 1–6 happen at first boot. | `ssh admin@host sudo -n true` works from a second terminal |
| 2 | **SSH**: drop-in `/etc/ssh/sshd_config.d/10-hardening.conf` with `PermitRootLogin no`, `PasswordAuthentication no`, `KbdInteractiveAuthentication no`. Run `sshd -t` and reload, **keeping the old session open** until a new login works. | `sshd -T` shows both `no` |
| 3 | **Updates**: full upgrade, then automatic security updates (`unattended-upgrades` / `dnf-automatic-install.timer`). | apt `Unattended-Upgrade "1"` / the timer is active |
| 4 | **Firewall**: default deny incoming; allow 22, 80, 443 only (`ufw` on Debian/Ubuntu, `firewalld` on RHEL). Allow SSH **before** enabling. | `ufw status` active / `firewall-cmd --state` running |
| 5 | **Time + logs**: NTP on (`timedatectl set-ntp true`); journald persistent. | `NTP=yes` |
| 6 | **fail2ban**: the `sshd` jail with the systemd backend (or CrowdSec). | `systemctl is-active fail2ban` |
| 7 | **Runtime**: Podman (rootless, `loginctl enable-linger`) or Docker from the vendor repo. With Docker, published ports skip ufw: publish only the proxy, everything else on `127.0.0.1`. | the containers `setup` doctor is green |
| 8 | **Proxy + TLS**: Caddy on 80/443 with automatic HTTPS. | `curl -I https://<domain>` from outside |
| 9 | **Backups**: restic to a second location on a timer, database dumps first. | one restore tested and dated |
| 10 | **Monitoring**: an outside uptime check (Uptime Kuma or a hosted pinger) and host metrics (node_exporter on `127.0.0.1` or a private network). Alert on disk, not only on downtime. | an alert has fired once on purpose |

Ongoing config of more than one box belongs in Ansible (one playbook, run from git), not in
hand-typed shell. [`references/tools.md`](references/tools.md) has the tool choices and why.

## Audit

Run before step 1 (what you were given) and after step 10 (what you hand over):

```bash
S=skills/shipped/software-engineer/devops/server-setup/scripts
uv run --no-project python $S/server_audit.py --print-collector | ssh admin@host sh > host.bundle
uv run --no-project python $S/server_audit.py host.bundle            # --allow-port 8443 for a port that must be public
```

The collector is plain `sh`, so the server needs no Python or uv. It runs only the read-only commands
in `ALLOWLIST`, root ones through `sudo -n`, so it never prompts. Through a jump host:
`ssh -J jump admin@host sh`. Exit 1 means a HIGH finding; **exit 2 means a check that can raise HIGH
could not be read** (no sudo), so the host is not clean: re-run as a user with `sudo -n`.

| Severity | Means | Rules |
|---|---|---|
| HIGH | takeover from the internet now | `ssh-password-auth`, `ssh-root-login`, `no-firewall` |
| UNKNOWN | could not read; never a pass | `ssh-unreadable`, `firewall-unreadable`, `ports-unreadable`, `time-unreadable` |
| MEDIUM | one mistake from a hole | `port-exposed`, `auto-updates-off`, `time-sync-off` |
| LOW | weakens recovery or ops | `reboot-pending`, `fail2ban-inactive`, `disk-full` |

The bundle and the table are the before / after evidence of a [`change`](../change/SKILL.md) report.
Keep both bundles; a diff of the two shows what the work changed.

## Rules

- **Never lock yourself out**: keep one session open across every SSH or firewall change, and allow SSH before enabling the firewall.
- **Keys only, never passwords.** No password goes on a command line, into cloud-init or into a report.
- **No `curl | sh`** for tools; use the distro package or the vendor's repo.
- **The audit's output is the proof**, not "I ran the commands".

## Tests

```bash
uv run --no-project python scripts/server_audit.py --selftest
```
