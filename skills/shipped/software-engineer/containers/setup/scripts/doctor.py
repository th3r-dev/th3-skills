#!/usr/bin/env python3
"""Report which container tools are installed and how to install the missing ones.

Run: python doctor.py [--json] [--selftest]
Exit 1 when no container runtime (podman or docker) is on PATH.
"""
import json
import platform
import shutil
import subprocess
import sys

TOOLS = [
    ("podman", "runtime", "--version",
     {"Darwin": "brew install podman && podman machine init && podman machine start",
      "Linux": "sudo apt-get install -y podman (Fedora/RHEL: sudo dnf install -y podman)",
      "Windows": "winget install -e --id RedHat.Podman && podman machine init && podman machine start"}),
    ("docker", "runtime", "--version",
     {"Darwin": "brew install --cask docker",
      "Linux": "https://docs.docker.com/engine/install/",
      "Windows": "winget install -e --id Docker.DockerDesktop"}),
    ("hadolint", "lint", "--version",
     {"Darwin": "brew install hadolint",
      "Linux": "podman pull docker.io/hadolint/hadolint",
      "Windows": "scoop install hadolint"}),
    ("trivy", "scan", "--version",
     {"Darwin": "brew install trivy",
      "Linux": "https://trivy.dev/latest/getting-started/installation/",
      "Windows": "winget install -e --id AquaSecurity.Trivy"}),
    ("syft", "sbom", "version",
     {"Darwin": "brew install syft",
      "Linux": "https://github.com/anchore/syft#installation",
      "Windows": "scoop install syft"}),
    ("grype", "scan", "version",
     {"Darwin": "brew install grype",
      "Linux": "https://github.com/anchore/grype#installation",
      "Windows": "scoop install grype"}),
    ("dive", "layers", "--version",
     {"Darwin": "brew install dive",
      "Linux": "https://github.com/wagoodman/dive#installation",
      "Windows": "winget install -e --id wagoodman.dive"}),
    ("cosign", "sign", "version",
     {"Darwin": "brew install cosign",
      "Linux": "https://docs.sigstore.dev/cosign/system_config/installation/",
      "Windows": "winget install -e --id Sigstore.Cosign"}),
]


def version(binary, flag, which=shutil.which, run=subprocess.run):
    path = which(binary)
    if not path:
        return None
    try:
        out = run([path, flag], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return "installed, version unknown"
    line = (out.stdout or out.stderr).strip().splitlines()
    return line[0] if line else "installed, version unknown"


def check(system=None, which=shutil.which, run=subprocess.run):
    system = system or platform.system()
    rows = []
    for name, role, flag, install in TOOLS:
        found = version(name, flag, which, run)
        rows.append({"tool": name, "role": role, "version": found,
                     "install": None if found else install.get(system, install["Linux"])})
    return rows


def has_runtime(rows):
    return any(r["version"] for r in rows if r["role"] == "runtime")


def selftest():
    fake_which = lambda b: f"/bin/{b}" if b in ("podman", "trivy") else None
    fake_run = lambda cmd, **_: subprocess.CompletedProcess(cmd, 0, stdout=f"{cmd[0]} 1.0\n", stderr="")
    rows = check("Darwin", fake_which, fake_run)
    by = {r["tool"]: r for r in rows}
    assert by["podman"]["version"] == "/bin/podman 1.0", by["podman"]
    assert by["podman"]["install"] is None
    assert by["hadolint"]["install"] == "brew install hadolint"
    assert has_runtime(rows)
    assert not has_runtime(check("Linux", lambda b: None, fake_run))
    assert check("Plan9", lambda b: None, fake_run)[0]["install"].startswith("sudo apt-get")
    print("selftest ok")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    rows = check()
    if "--json" in argv:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            state = r["version"] or f"missing -> {r['install']}"
            print(f"{r['tool']:<9} {r['role']:<8} {state}")
    if not has_runtime(rows):
        print("no container runtime found: install podman (preferred) or docker", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
