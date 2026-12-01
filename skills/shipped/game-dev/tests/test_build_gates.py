"""Tests for scripts/build_gates.py."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_gates as bg  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_gates.py"


def test_selftest_passes():
    assert bg.selftest() == 0


def test_round_marker_variants():
    issues = [
        {"number": 1, "title": "still floats after round 4", "state": "OPEN"},
        {"number": 2, "title": "Grounding round 6", "state": "OPEN"},
        {"number": 3, "title": "PR 791 r10: flags float", "state": "OPEN"},
    ]
    assert len(bg.check_rounds(issues)) == 3


def test_third_round_is_allowed():
    issues = [{"number": 1, "title": "walkway seam, round 3", "state": "OPEN"}]
    assert bg.check_rounds(issues) == []


def test_part_numbers_are_not_rounds():
    issues = [{"number": 1, "title": "arm 4 joint 004 steps 1.79", "state": "OPEN"}]
    assert bg.check_rounds(issues) == []


def test_citations_need_an_issue_that_exists():
    issues = [
        {"number": 1, "title": "root", "state": "CLOSED"},
        {"number": 2, "title": "after #1", "state": "OPEN"},
        {"number": 3, "title": "after #1", "state": "OPEN"},
        {"number": 4, "title": "after #999", "state": "OPEN"},
    ]
    assert bg.check_citations(issues) == []
    issues.append({"number": 5, "title": "again #1", "state": "OPEN"})
    out = bg.check_citations(issues)
    assert len(out) == 1
    assert "#1 has 3 follow-up" in out[0]


def test_ignore_drops_a_tracking_issue():
    issues = [
        {"number": 100, "title": "the vision", "state": "OPEN"},
        {"number": 101, "title": "from #100", "state": "OPEN"},
        {"number": 102, "title": "from #100", "state": "OPEN"},
        {"number": 103, "title": "from #100", "state": "OPEN"},
    ]
    assert len(bg.check_citations(issues)) == 1
    assert bg.check_citations(issues, ignore={100}) == []


def test_ceiling_counts_only_open():
    issues = [{"number": i, "title": "x", "state": "CLOSED"} for i in range(50)]
    assert bg.check_ceiling(issues, 20) == []


def test_milestone_blocks_work_two_ahead():
    issues = [
        {"number": 1, "title": "slice bug", "state": "OPEN", "milestone": {"title": "M2 mountain"}},
        {"number": 2, "title": "pets", "state": "OPEN", "milestone": {"title": "M3 town"}},
    ]
    out = bg.check_milestone(issues, "M1 slice")
    assert len(out) == 1
    assert "#2" in out[0]


def test_milestone_requires_a_played_record():
    assert bg.check_milestone([], None)


def test_milestone_accepts_plain_string_milestones():
    issues = [{"number": 1, "title": "x", "state": "OPEN", "milestone": "Phase 3"}]
    assert len(bg.check_milestone(issues, "Phase 1")) == 1


def _run(cwd, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, cwd=str(cwd),
    )


def test_cli_exits_nonzero_on_violation(tmp_path):
    (tmp_path / "board.json").write_text(json.dumps(bg.FIXTURE), encoding="utf-8")
    proc = _run(tmp_path, "--from", "board.json", "--played", "M1")
    assert proc.returncode == 1
    assert "violation" in proc.stdout


def test_cli_clean_board_exits_zero(tmp_path):
    (tmp_path / "board.json").write_text(json.dumps([
        {"number": 1, "title": "orb pickup", "state": "OPEN", "milestone": {"title": "M1 slice"}},
    ]), encoding="utf-8")
    proc = _run(tmp_path, "--from", "board.json", "--played", "M1")
    assert proc.returncode == 0, proc.stdout


def test_cli_refuses_a_path_outside_the_working_folder(tmp_path):
    (tmp_path / "board.json").write_text(json.dumps(bg.FIXTURE), encoding="utf-8")
    work = tmp_path / "work"
    work.mkdir()
    proc = _run(work, "--from", "../board.json", "--played", "M1")
    assert proc.returncode != 0
    assert "outside the working folder" in (proc.stderr + proc.stdout)


def test_inside_work_allows_a_relative_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "board.json").write_text("[]", encoding="utf-8")
    assert bg.inside_work("board.json", "--from").endswith("board.json")
