---
name: containers-setup
description: Use this skill to set up a machine for container work, or to check what is already installed. Triggers include "install podman", "install docker", "set up containers", "which container tools do I need", "trivy / hadolint / syft / grype / dive / cosign not found", "podman machine won't start", "ติดตั้ง podman". One stdlib script reports every tool's version and the install command for the missing ones on macOS, Linux and Windows.
---

# Containers: tool setup

## Workflow

1. **Check first.** `uv run --no-project python scripts/doctor.py` (or `--json`). It changes nothing. Exit 1 means no runtime.
2. **Install only what the job needs.** Show the install line the doctor printed and get a yes before running it.
3. **Re-run the doctor** and paste its output as the proof.

| Tool | Role | Needed for |
|---|---|---|
| `podman` (preferred) or `docker` | runtime | building and running anything |
| `hadolint` | lint | Containerfile lint, the `images` sub-skill |
| `trivy` or `grype` | scan | CVEs and misconfig, the `security-audit` sub-skill |
| `syft` | sbom | the SBOM that ships with a release image |
| `dive` | layers | finding what makes an image big |
| `cosign` | sign | signing and verifying release images |

## Runtime notes

- **Podman first**: daemonless, rootless by default, same CLI as Docker (`alias docker=podman` works for most scripts).
- **macOS / Windows** run Podman in a VM: `podman machine init` once, `podman machine start` per boot. On Windows it is a WSL2 distro.
- **Rootless Linux** needs `/etc/subuid` and `/etc/subgid` entries for the user (`podman system migrate` after adding them).
- Scanners that read the runtime socket under Podman: `systemctl --user enable --now podman.socket`, then `DOCKER_HOST=unix://$XDG_RUNTIME_DIR/podman/podman.sock`.
- No tool goes in with `curl | sh`. Use the package manager line, or the vendor's release with its checksum.

## Tests

```bash
uv run --no-project python scripts/doctor.py --selftest
```
