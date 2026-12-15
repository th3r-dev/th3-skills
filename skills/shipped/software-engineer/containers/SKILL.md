---
name: software-engineer-containers
description: >-
  Container toolkit, one skill with sub-skills. (1) setup: check and install the container tools
  (podman or docker, hadolint, trivy, syft, grype, dive, cosign) on macOS, Linux and Windows;
  (2) images: write, review or shrink a Containerfile / Dockerfile from a best-practices reference and
  reference images per stack (multi-stage, pinned digest, non-root, small); (3) server: run a stack on one server with Podman Quadlet
  or Compose (restart, boot, healthchecks, limits, log rotation, secrets, ports behind a Caddy proxy, auto-update
  with rollback, volume backups), linted by one stdlib script and smoke tested live (TLS, login, authenticated calls, database, logs) by another; (4) security-audit: a static
  audit of the build file, an image CVE and secret scan, an SBOM and a runtime check, as one findings
  table; (5) podman: reclaim Podman disk space (prune, fstrim, compact the WSL ext4.vhdx). Use WHENEVER
  the work is "install podman / docker", "containerize this", "write a Dockerfile", "image too big",
  "scan this image", "container security audit", "secrets in the image", "podman storage too big",
  "deploy with compose", "quadlet", "run it as a service", "start on boot", "auto-update containers", "watchtower",
  "reverse proxy for my containers", "รัน container บน server", "is it really up", "smoke test the stack", "test the login after deploy", "เช็คว่า service ใช้ได้จริง",
  "ติดตั้ง podman", "ตรวจ security ของ container", "ดิสก์เต็มเพราะ podman". Read the sub-skill's SKILL.md
  before acting.
---

# containers: sub-skills

| When the work is… | Read | Scripts |
|---|---|---|
| "install podman / docker", "which tools do I need", a tool not found | [`setup/SKILL.md`](setup/SKILL.md) | `setup/scripts/doctor.py` (stdlib, read-only) |
| "write a Dockerfile", "containerize", "image too big", "which base image" | [`images/SKILL.md`](images/SKILL.md) + [`references/best-practices.md`](images/references/best-practices.md) | — |
| "deploy with compose / quadlet", "run it as a service", "start on boot", "auto-update", "reverse proxy", "back up a volume" | [`server/SKILL.md`](server/SKILL.md) + [`references/`](server/references/) (reference stack: Quadlet + Compose, operations notes) | `server/scripts/stack_lint.py` (stdlib), `server/scripts/smoke.py` (is it really up: login, calls, DB, logs) |
| "scan this image", "is this container secure", "secrets in the image" | [`security-audit/SKILL.md`](security-audit/SKILL.md) | `security-audit/scripts/audit.py` (stdlib) |
| "podman storage too big", "ext4.vhdx keeps growing", "prune / compact podman" | [`podman/SKILL.md`](podman/SKILL.md) | `podman/scripts/reclaim.py` (stdlib, `--dry-run`) |

The usual chain for a new service: `setup` → `images` → `security-audit` → `server`.

## Rules every sub-skill keeps

- **No comments in code** ([the group rule](../SKILL.md#rules-every-sub-skill-keeps)); the plugin's PostToolUse hook blocks a Write or Edit that adds one.
- **Podman first**, Docker when the project already uses it. Commands are written for `podman`; `docker` takes the same flags.
- **Measure before and after.** Report the tool's own numbers (`podman system df`, image size, scanner counts), never an estimate.
- **Nothing is deleted or installed without a yes.** Show the dry run or the install line first. Removing volumes can lose data.
- **Say what else stops.** A step that shuts down WSL stops every distro, not just this runtime.

## Tests

```bash
cd skills/shipped/software-engineer/containers && uv run --no-project python -m pytest -q     # needs: pytest
uv run --no-project python setup/scripts/doctor.py --selftest
uv run --no-project python security-audit/scripts/audit.py --selftest
uv run --no-project python podman/scripts/reclaim.py --help > /dev/null
uv run --no-project python server/scripts/stack_lint.py --selftest
uv run --no-project python server/scripts/smoke.py --selftest
```
