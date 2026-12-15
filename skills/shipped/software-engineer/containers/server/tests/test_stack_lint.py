import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import stack_lint

REF = Path(__file__).resolve().parents[1] / "references"


def compose_cli():
    for argv in (["docker", "compose"], ["podman", "compose"]):
        if shutil.which(argv[0]) and subprocess.run(argv + ["version"], capture_output=True).returncode == 0:
            return argv
    return None


def podman_major():
    if not shutil.which("podman"):
        return 0
    out = subprocess.run(["podman", "--version"], capture_output=True, text=True).stdout
    found = re.search(r"(\d+)\.", out)
    return int(found.group(1)) if found else 0


def test_selftest():
    stack_lint.selftest()


def test_reference_quadlet_has_nothing_above_info(monkeypatch):
    monkeypatch.chdir(REF)
    rows = stack_lint.lint(stack_lint.load("quadlet"))
    assert {r["severity"] for r in rows} <= {"INFO"}, rows
    assert len(stack_lint.load("quadlet")) == 3


def test_reference_compose_is_valid_and_clean(tmp_path):
    cli = compose_cli()
    if not cli:
        pytest.skip("no docker compose / podman compose")
    out = subprocess.run(cli + ["-f", str(REF / "compose.yaml"), "config", "--format", "json"],
                         capture_output=True, text=True, cwd=REF)
    assert out.returncode == 0, out.stderr
    json_text = out.stdout[out.stdout.index("{"):]
    rows = stack_lint.lint(stack_lint.from_compose(json.loads(json_text), "compose.yaml"))
    assert {r["severity"] for r in rows} <= {"INFO"}, rows


def test_reference_quadlet_generates(tmp_path):
    gen = Path("/usr/libexec/podman/quadlet")
    if not gen.exists() or podman_major() < 5:
        pytest.skip("needs the Podman 5+ quadlet generator")
    for f in (REF / "quadlet").iterdir():
        shutil.copy(f, tmp_path / f.name)
    out = subprocess.run([str(gen), "-dryrun", "-user"], capture_output=True, text=True,
                         env={"QUADLET_UNIT_DIRS": str(tmp_path), "PATH": "/usr/bin:/bin"})
    assert out.returncode == 0, out.stderr
    assert out.stdout.count("ExecStart=/usr/bin/podman run") == 3


def test_stdin_and_exit_code():
    bad = json.dumps(stack_lint.SELFTEST_BAD_COMPOSE)
    assert stack_lint.main(["-"], io.StringIO(bad)) == 1
    good = json.dumps(stack_lint.SELFTEST_GOOD_COMPOSE)
    assert stack_lint.main(["-"], io.StringIO(good)) == 0


def test_loopback_and_edge_ports_pass_but_db_on_443_does_not():
    db = stack_lint.from_quadlet("[Container]\nImage=postgres:17\nPublishPort=443:5432\n", "db.container")
    assert "port-all-interfaces" in {r["rule"] for r in stack_lint.lint([db])}
    local = stack_lint.from_quadlet("[Container]\nImage=postgres:17\nPublishPort=127.0.0.1:5432:5432\n", "x")
    assert "port-all-interfaces" not in {r["rule"] for r in stack_lint.lint([local])}


def test_secret_file_env_and_digest_are_fine():
    s = stack_lint.from_quadlet("[Container]\nImage=x/app@sha256:abc\nEnvironment=TOKEN_FILE=/run/secrets/t\n", "x")
    rules = {r["rule"] for r in stack_lint.lint([s])}
    assert not rules & {"secret-in-env", "image-unpinned"}, rules


def test_refuses_files_outside_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="outside the current directory"):
        stack_lint.main(["/etc/hosts"])
