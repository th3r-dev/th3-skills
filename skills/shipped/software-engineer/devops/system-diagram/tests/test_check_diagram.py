import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_diagram.py"
sys.path.insert(0, str(SCRIPT.parent))
cd = pytest.importorskip("check_diagram")


def test_selftest_passes():
    assert cd.main(["--selftest"]) == 0


def test_paper_size_orientation():
    assert cd.paper_size("a3", "landscape") == (420, 297)
    assert cd.paper_size("A3", "portrait") == (297, 420)


def test_png_wrong_dpi_fails(tmp_path):
    f = tmp_path / "x.png"
    cd.write_png(f, 4961, 3508, 150)
    results = dict((n, ok) for n, ok, _ in cd.check_png(f, "A3", "landscape", 300))
    assert results == {"A3 at 300 dpi": True, "dpi stamped": False}


def test_px_fonts_convert_to_points(tmp_path):
    f = tmp_path / "d.svg"
    f.write_text('<svg><text font-size="12px">LB</text></svg>', encoding="utf-8")
    assert cd.check_text(f, 9, [])[0][1] is True
    assert cd.check_text(f, 10, [])[0][1] is False


def test_text_command_exit_code(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "d.html"
    f.write_text("<div>Status: Live</div>", encoding="utf-8")
    assert cd.main(["text", str(f), "--ban", r"\bLive\b"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_file_outside_cwd_refused(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        cd.main(["text", "/etc/hosts"])
