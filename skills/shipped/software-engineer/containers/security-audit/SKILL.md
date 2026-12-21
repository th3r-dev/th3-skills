---
name: containers-security-audit
description: >-
  Use this skill to audit a container for security: a Containerfile or Dockerfile review, an image CVE scan, an SBOM, secrets baked into layers, a container running as root, or the runtime flags of a running container. Triggers include "is this image secure", "scan this image", "container security audit", "trivy / grype report", "secrets in the image", "harden this container", "ตรวจ security ของ container". Runs a static audit of the build file (stdlib script), then trivy or grype on the built image, then a runtime check, and writes one findings table with a fix per row.
---

# Containers: security audit

Only audit images and containers the user owns or is authorised to test.

## Workflow

1. **Build file**: `uv run --no-project python scripts/audit.py Containerfile [--json]`. Exit 1 means a HIGH finding (secret in `ENV`/`ARG`, `curl | sh`, final stage runs as root). Add `hadolint Containerfile` when it is installed.
2. **Image CVEs**: `trivy image --severity HIGH,CRITICAL --ignore-unfixed <image>` (or `grype <image> --only-fixed`). Run `../setup/scripts/doctor.py` first if neither is found.
3. **Secrets in layers**: `trivy image --scanners secret <image>`. A secret found here is already leaked: rotate it, then rebuild. Deleting it in a later layer does not remove it.
4. **SBOM**: `syft <image> -o spdx-json > sbom.spdx.json` when the image is a release.
5. **Runtime** (running container): `podman inspect <ctr>` and check `User`, `Privileged`, `CapAdd`, `ReadonlyRootfs`, `SecurityOpt`, host mounts (`/`, `/var/run/docker.sock`, `/run/podman/podman.sock`) and `NetworkMode=host`.
6. **Report** one table, most severe first, with a fix per row:

| Severity | Where | Finding | Fix |
|---|---|---|---|
| HIGH | Containerfile L3 | `ENV DB_PASSWORD` bakes a secret | `RUN --mount=type=secret,id=db`; rotate the password |

## Severity

- **HIGH**: a secret in the image, root plus a host mount or `--privileged`, a fixable CRITICAL CVE in a package the app loads, `curl | sh` in the build.
- **MEDIUM**: runs as root, a floating base tag, `ADD` from a URL, extra capabilities, port 22.
- **LOW / INFO**: no digest pin, apt cache left behind, no `HEALTHCHECK`.

Say plainly when a CVE has no fix or sits in a package the app never loads. Do not fail an image on noise.

## Tests

```bash
uv run --no-project python scripts/audit.py --selftest
```
