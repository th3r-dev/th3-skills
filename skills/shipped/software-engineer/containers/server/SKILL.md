---
name: containers-server
description: Use this skill to run a container stack on one server so it survives reboots, crashes, updates and bad deploys. Covers Podman Quadlet (systemd units) first and Docker / Podman Compose when the project already uses it, plus a reverse proxy with automatic TLS, healthchecks, restart and boot, memory limits, log rotation, secrets, published ports, image updates and volume backups. Triggers include "deploy this with compose", "run it as a service", "quadlet", "systemd container", "start on boot", "auto-update containers", "watchtower", "reverse proxy for my containers", "compose for production", "back up a volume", "รัน container บน server". One stdlib script lints Quadlet units or resolved Compose JSON into one findings table.
---

# Containers: run a stack on a server

The host comes first: a hardened, firewalled box (the devops `server-setup` sub-skill).
The images come from [`images`](../images/SKILL.md) and pass [`security-audit`](../security-audit/SKILL.md).
This sub-skill wires them into a stack that keeps running.

Start from the reference stack (app + Caddy + Postgres) in [`references/`](references/): [`quadlet/`](references/quadlet/)
and [`compose.yaml`](references/compose.yaml) are the same stack. The why behind each line is in
[`references/operations.md`](references/operations.md).

## Pick the format

| The server… | Use |
|---|---|
| runs Podman, or nothing yet | **Quadlet**: `.container` / `.volume` / `.network` units in `~/.config/containers/systemd/` (rootless) or `/etc/containers/systemd/` (rootful). systemd starts, restarts and orders them. `podman generate systemd` is deprecated. |
| already runs Docker Compose, or the team knows it | **Compose**: `compose.yaml` plus `restart: unless-stopped`; Docker starts it at boot. |
| needs more than one node | out of scope; that is Kubernetes or Nomad |

## Workflow

1. **Copy the reference** and change only image, env, ports and limits. Secrets go in `podman secret create` / Compose `secrets:` and reach the app as a `*_FILE` path, never as a plain env value.
2. **Lint**: `uv run --no-project python scripts/stack_lint.py quadlet/` or `docker compose config --format json | uv run --no-project python scripts/stack_lint.py -`. Exit 1 means a HIGH finding. Fix every MEDIUM, or say why it stays.
3. **Validate**: `/usr/libexec/podman/quadlet -dryrun -user` (Quadlet), `docker compose config -q` (Compose).
4. **Start**: `systemctl --user daemon-reload && systemctl --user start caddy` (rootless: also `loginctl enable-linger <user>` so it runs without a login, and `net.ipv4.ip_unprivileged_port_start=80` for ports 80/443), or `docker compose up -d`.
5. **Prove it**: the health status of every service (`podman healthcheck run <ctr>` / `docker compose ps`), the site over HTTPS from another machine, then one reboot and the same checks again.
6. **Updates**: pick one way and write it down. `podman auto-update` (with `AutoUpdate=registry`, `Notify=healthy` and a `HealthCmd` so a bad image rolls back; `--dry-run` first), or Renovate PRs that bump the pinned tags and deploy on merge. Watchtower was archived in Dec 2025; don't add it.
7. **Backups**: dump the database with its own tool (`pg_dump`) and back up the dump plus the named volumes with restic. A backup counts only after one restore has been tested.

## Rules

- **Only the proxy publishes on all interfaces**, and only 80/443. Everything else stays on the stack network or binds `127.0.0.1`. Docker-published ports skip ufw, so a `ufw deny` does not protect them.
- **Every service has** a pinned tag, a restart policy, a start-at-boot target, a memory limit, a healthcheck and rotated logs.
- **Never mount the runtime socket** into a container, and never run `--privileged`.
- **Report the tool's own output** (lint table, health status, `curl -I` from outside) before calling it done.

## Tests

```bash
uv run --no-project python scripts/stack_lint.py --selftest
```
