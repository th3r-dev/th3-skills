import csv
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
openpyxl = pytest.importorskip("openpyxl")
PIL = pytest.importorskip("PIL")
import make_qa_report as mk  # noqa: E402
import collect_export as ce  # noqa: E402


def write_csv(path, rows, header):
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def make_run(tmp_path, steps):
    ev = tmp_path / "evidence"
    (ev / "01_a" / "screenshots").mkdir(parents=True)
    PIL.Image.new("RGB", (1200, 600), "white").save(ev / "01_a" / "screenshots" / "01-open-page.png")
    PIL.Image.new("RGB", (400, 800), "white").save(ev / "01_a" / "screenshots" / "02-file.png")
    write_csv(ev / "01_a" / "steps.csv", steps, ["step", "action", "result", "evidence", "kind", "expected", "actual"])
    write_csv(ev / "index.csv", [
        {"no": 1, "title": "A · Excel", "sheet": "g1", "folder": "01_a", "result": "PASS", "actual": "ok see 01-open-page.png"},
        {"no": 2, "title": "B · PDF", "sheet": "g2", "folder": "01_a", "result": "FAIL", "actual": "wrong total"},
    ], ["no", "title", "sheet", "folder", "result", "actual"])
    write_csv(ev / "environment.csv", [{"key": "Build", "value": "v1"}], ["key", "value"])
    return ev


def args(**kw):
    return SimpleNamespace(**{"title": "T", "env": "UAT", "date": "NOV 9, 2026", "only_sheets": None, "tester": "QA team",
                              "draft": False, **kw})


def values(ws):
    return [c.value for row in ws.iter_rows() for c in row if c.value is not None]


GOOD = [
    {"step": 1, "action": "sign in", "result": "PASS", "evidence": "", "kind": "setup"},
    {"step": 2, "action": "open via ../scripts/run.py", "result": "PASS", "evidence": "screenshots/01-open-page.png",
     "expected": "'Total 3'", "actual": "Total 3"},
    {"step": 3, "action": "export", "result": "FAIL", "evidence": "screenshots/02-file.png", "expected": "file", "actual": "none"},
]


def test_build_report(tmp_path):
    ev = make_run(tmp_path, GOOD)
    wb = mk.build(ev, tmp_path / "r.xlsx", args(), mk.LABELS)
    assert wb.sheetnames == ["Summary", "Open items", "g1", "g2"]
    summary = values(wb["Summary"])
    assert "2 cases: PASS 1  FAIL 1" in summary
    assert "QA team" in summary
    assert "Build" in summary
    assert "1/2" in summary
    assert "50.0%" in summary
    tab = values(wb["g1"])
    assert "Step 2  PASS  open via" in tab
    assert len(wb["g1"]._images) == 2
    assert not [v for ws in wb for v in values(ws) if isinstance(v, str) and (".png" in v or "../" in v)]
    opened = values(wb["Open items"])
    assert "wrong total" in opened
    assert "3" in opened
    wb = mk.build(ev, tmp_path / "r.xlsx", args(only_sheets=["g2"]), mk.LABELS)
    assert wb.sheetnames == ["Summary", "Open items", "g2"]


def test_said_is_printed_and_the_trace_is_not(tmp_path):
    ev = make_run(tmp_path, GOOD)
    write_csv(ev / "01_a" / "steps.csv", [{**GOOD[2], "said": "no file came down", "actual": "trace step"}],
              ["step", "action", "result", "evidence", "expected", "said", "actual"])
    write_csv(ev / "index.csv", [{"no": 1, "title": "A", "sheet": "g1", "folder": "01_a", "result": "FAIL",
                                  "said": "export is not ready", "actual": "trace case"}],
              ["no", "title", "sheet", "folder", "result", "said", "actual"])
    wb = mk.build(ev, tmp_path / "r.xlsx", args(), mk.LABELS)
    assert all("export is not ready" in values(wb[s]) for s in wb.sheetnames)
    assert "no file came down" in values(wb["g1"])
    assert not [v for ws in wb for v in values(ws) if "trace" in str(v) or v == "said"]


def test_every_test_step_needs_evidence(tmp_path):
    ev = make_run(tmp_path, GOOD[:2] + [{"step": 3, "action": "export", "result": "PASS", "evidence": ""}])
    out, strict = tmp_path / "r.xlsx", args()
    with pytest.raises(SystemExit, match="step 3: no evidence"):
        mk.build(ev, out, strict, mk.LABELS)
    wb = mk.build(ev, out, args(draft=True), mk.LABELS)
    assert "(no screenshot for this step)" in values(wb["g1"])


def test_scrub_keeps_the_finding_and_drops_the_tree():
    text = "PASS 31 rows (07-a.png) via ../scripts/picker.py\nหลักฐาน: d16-*.png · picker.toon\nAuthorization: Bearer abcdefghijklmnop"
    assert mk.scrub(text) == "PASS 31 rows via\n[redacted]"
    assert mk.scrub("GET https://app.example.test/api/list 200") == "GET https://app.example.test/api/list 200"


def test_default_tester_from_git(monkeypatch):
    conf = {("config", "--get", "qa.org"): "", ("remote", "get-url", "origin"): "git@github.com:acme-org/app.git",
            ("config", "--get", "qa.team"): "QA", ("config", "--get", "user.name"): "ทดสอบ นามสมมุติ"}
    monkeypatch.setattr(mk, "git", lambda *a: conf[a])
    assert mk.default_tester(mk.LABELS) == "Development team acme-org · QA · ทดสอบ นามสมมุติ"
    assert mk.remote_owner("https://github.com/th3r-dev/th3-skills.git") == "th3r-dev"


def test_status_words_failure_first():
    ui = ce.DEFAULT_UI
    assert ce.status_words("สร้างรายงาน สำเร็จ", ui) == (True, False)
    assert ce.status_words("สร้างรายงาน ไม่สำเร็จ", ui) == (False, True)
    assert ce.status_words("Completed", ce.deep_merge(ui, {"success_words": ["Completed"]})) == (True, False)


def test_deep_merge_keeps_defaults():
    ui = ce.deep_merge(ce.DEFAULT_UI, {"captions": {"open-page": "x"}, "refresh": "R"})
    assert ui["captions"]["open-page"] == "x" and ui["captions"]["error"] == ce.DEFAULT_UI["captions"]["error"]
    assert ui["refresh"] == "R" and ui["alert"] == ".swal2-popup"


def test_contain_rejects_escaping_paths(tmp_path):
    base = tmp_path / "ev"
    base.mkdir()
    assert ce.contain(base, "01_a/steps.csv") == str(base.resolve() / "01_a" / "steps.csv")
    with pytest.raises(ValueError):
        ce.contain(base, "../outside")
    with pytest.raises(ValueError):
        ce.contain(base, str(tmp_path / "other"))
    (tmp_path / "other").mkdir()
    (base / "link").symlink_to(tmp_path / "other")
    with pytest.raises(ValueError):
        ce.contain(base, "link/x.csv")


def test_save_download_strips_directories(tmp_path):
    class Dw:
        suggested_filename = "../../evil.csv"
        url = ""

        def failure(self):
            return None

        def save_as(self, path):
            Path(path).write_bytes(b"a,b\n")

    f = ce.save_download(None, Dw(), tmp_path)
    assert f.parent == tmp_path.resolve()
    assert f.name == "evil.csv"
