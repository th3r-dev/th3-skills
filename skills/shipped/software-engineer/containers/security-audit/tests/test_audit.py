import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit


def test_selftest():
    audit.selftest()


def test_exit_code_follows_high_findings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bad = tmp_path / "Containerfile"
    bad.write_text("FROM alpine:3.20@sha256:a\nHEALTHCHECK NONE\n")
    assert audit.main([str(bad)]) == 1
    bad.write_text("FROM alpine:3.20@sha256:a\nUSER app\nHEALTHCHECK NONE\n")
    assert audit.main([str(bad)]) == 0


def test_secret_mount_is_not_a_finding():
    text = "FROM alpine:3.20@sha256:a\nRUN --mount=type=secret,id=token cat /run/secrets/token\nUSER app\nHEALTHCHECK NONE\n"
    assert audit.audit(text) == []


def test_reference_images_pass():
    import re
    ref = Path(__file__).resolve().parents[2] / "images" / "references" / "reference-images.md"
    blocks = re.findall(r"```dockerfile\n(.*?)```", ref.read_text(), re.S)
    assert len(blocks) == 3
    for block in blocks:
        assert audit.audit(block) == [], block


def test_refuses_files_outside_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    try:
        audit.main(["/etc/hosts"])
    except SystemExit as e:
        assert "outside the current directory" in str(e)
    else:
        raise AssertionError("read a file outside the current directory")
