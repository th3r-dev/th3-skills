"""Tests for harness/scripts/harness.py."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import harness as h  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "harness.py"
SKILL_MD = "SKILL.md"
CLAUDE_MD = "CLAUDE.md"


def _skill(root: Path, where: str, name: str) -> None:
    d = root / where / name
    d.mkdir(parents=True)
    (d / SKILL_MD).write_text("stub", encoding="utf-8")


def test_selftest_passes():
    assert h.selftest() == 0


def test_rokit_pins_parses_only_the_tools_table(tmp_path):
    (tmp_path / "rokit.toml").write_text(
        '[tools]\nrojo = "rojo-rbx/rojo@7.6.1"\nlune = "lune-org/lune@0.10.4"\n'
        '\n[other]\nrojo = "ignored"\n',
        encoding="utf-8",
    )
    pins = h.rokit_pins(tmp_path)
    assert pins["rojo"] == "rojo-rbx/rojo@7.6.1"
    assert pins["lune"] == "lune-org/lune@0.10.4"
    assert "other" not in pins


def test_rokit_pins_empty_without_a_tools_table(tmp_path):
    (tmp_path / "rokit.toml").write_text("[package]\nname = 'x'\n", encoding="utf-8")
    assert h.rokit_pins(tmp_path) == {}


def test_a_pinned_tool_that_is_not_installed_is_a_miss():
    state, detail = h.probe_tool("definitely-not-a-real-tool", {"definitely-not-a-real-tool": "a/b@1"})
    assert state == h.MISSING
    assert "rokit install" in detail


def test_an_unpinned_tool_on_path_is_not_assessed():
    state, detail = h.probe_tool("python3", {})
    assert state == h.UNASSESSED
    assert "drift" in detail


def test_eol_pin_detected(tmp_path):
    (tmp_path / ".gitattributes").write_text("*.luau text eol=lf\n", encoding="utf-8")
    state, _ = h.probe_eol(tmp_path)
    assert state == h.PRESENT


def test_missing_gitattributes_is_a_miss(tmp_path):
    state, detail = h.probe_eol(tmp_path)
    assert state == h.MISSING
    assert "eol=lf" in detail


def test_studio_mcp_config_is_never_better_than_not_assessed(tmp_path):
    (tmp_path / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"Roblox_Studio": {"command": "x"}}}), encoding="utf-8"
    )
    state, detail = h.probe_studio_mcp(tmp_path)
    assert state == h.UNASSESSED
    assert "unprovable" in detail


def test_studio_mcp_absent_is_a_miss(tmp_path):
    state, _ = h.probe_studio_mcp(tmp_path)
    assert state == h.MISSING


def test_skill_resolves_from_a_repo_bucket(tmp_path):
    _skill(tmp_path, "skills/shipped", "game-dev")
    assert h.skill_source(tmp_path, "game-dev") == "in this repo"


def test_skill_resolves_when_vendored(tmp_path):
    _skill(tmp_path, ".claude/skills", "game-dev")
    assert h.skill_source(tmp_path, "game-dev") == "vendored"


def test_unresolvable_skill_reference_is_a_miss(tmp_path):
    (tmp_path / CLAUDE_MD).write_text(
        "- Skills: `th3-skills:game-dev` before writing Luau\n", encoding="utf-8"
    )
    state, detail = h.probe_skills(tmp_path)
    assert state == h.MISSING
    assert "game-dev" in detail


def test_a_vendored_reference_resolves(tmp_path):
    (tmp_path / CLAUDE_MD).write_text("- Skills: `th3-skills:game-dev`\n", encoding="utf-8")
    _skill(tmp_path, ".claude/skills", "game-dev")
    state, _ = h.probe_skills(tmp_path)
    assert state == h.PRESENT


def test_labels_are_not_read_as_skill_references(tmp_path):
    (tmp_path / CLAUDE_MD).write_text(
        "Labels: status:needs-review, agent:roblox-dev, asset:write\n", encoding="utf-8"
    )
    state, detail = h.probe_skills(tmp_path)
    assert state == h.PRESENT
    assert "no skill references" in detail


def test_for_model_asks_only_for_blender(tmp_path):
    rows = h.doctor(tmp_path, ["model"])
    assert len(rows) == 1
    assert rows[0]["capability"] == "blender"


def test_unknown_task_is_rejected():
    try:
        h.wanted(["not-a-task"])
    except ValueError as exc:
        assert "unknown --for" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_cli_json_exits_nonzero_when_a_capability_is_short(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "doctor", "--for", "model", "--json"],
        capture_output=True, text=True, cwd=str(tmp_path),
    )
    assert proc.returncode == 1
    assert "blender" in proc.stdout


def test_cli_refuses_a_root_outside_the_working_folder(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "doctor", "--root", "..", "--for", "model"],
        capture_output=True, text=True, cwd=str(work),
    )
    assert proc.returncode != 0
    assert "outside the working folder" in (proc.stderr + proc.stdout)
