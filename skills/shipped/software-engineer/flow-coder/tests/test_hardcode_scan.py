import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import hardcode_scan as hs


def test_threshold_flagged_in_code():
    assert hs.scan([("app/rules.py", 3, "if resp.status_code == 302:")], []) == [("app/rules.py", 3, "threshold", "== 302")]


def test_threshold_skipped_in_test_files():
    for path in ["tests/test_login.py", "app/tests/x.py", "pkg/login_test.go", "src/login.spec.ts",
                 "src/login.test.js", "src\\__tests__\\a.js", "test_api.py"]:
        assert hs.scan([(path, 1, "assert r.status_code == 302")], []) == [], path


def test_secret_still_flagged_in_test_files():
    found = hs.scan([("tests/test_api.py", 1, 'token = "abcd1234"')], [])
    assert [k for _, _, k, _ in found] == ["secret"]


def test_test_word_inside_name_is_not_a_test_file():
    assert not hs.is_test_file("app/latest/rules.py")
    assert not hs.is_test_file("app/contest.py")
    assert not hs.is_test_file("app/test_data.json")


def test_allow_regex():
    assert hs.scan_line('BASE = "https://api.github.com"', [re.compile(r"api\.github\.com")]) == []


def test_selftest_passes():
    hs.selftest()
