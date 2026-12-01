<p align="center"><img src="assets/hero.svg" width="100%" alt="containers: set up the tools, build a small non-root image, audit it, and win back Podman disk."></p>

# containers

Container toolkit, part of [`software-engineer`](../SKILL.md).

| Sub-skill | What it does |
|---|---|
| [`setup`](setup/SKILL.md) | Reports which container tools are installed (podman, docker, hadolint, trivy, syft, grype, dive, cosign) and the install line for each missing one on macOS, Linux and Windows |
| [`images`](images/SKILL.md) | Writes or reviews a Containerfile from a best-practices reference and reference images for Python, Node.js and Go: multi-stage, pinned digest, non-root, small |
| [`security-audit`](security-audit/SKILL.md) | Static audit of the build file, image CVE and secret scan, SBOM and runtime check, reported as one findings table with a fix per row |
| [`podman`](podman/SKILL.md) | Reclaims Podman disk space on Windows, macOS and Linux: prunes unused images, runs `fstrim` in the Podman machine, and on Windows compacts the WSL `ext4.vhdx` so the space returns to the host |

The agent's instructions are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill software-engineer
```
