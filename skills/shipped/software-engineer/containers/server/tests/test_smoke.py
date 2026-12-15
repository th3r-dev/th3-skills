import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smoke

REF = Path(__file__).resolve().parents[1] / "references" / "smoke.toon"


def test_selftest():
    smoke.selftest()


def test_reference_spec_is_valid():
    spec = smoke.load_toon(REF.read_text(encoding="utf-8"))
    assert smoke.validate(spec) == []
    assert {c["kind"] for c in spec["checks"]} == {"http", "login", "cmd"}
    by_name = {c["name"]: c for c in spec["checks"]}
    assert by_name["app-restarts"]["target"] == "sh -c 'test $(systemctl --user show app -p NRestarts --value) -eq 0'"
    assert by_name["db"]["target"] == 'podman exec db psql -U app -d app -tAc "select 1"'
    assert by_name["db-not-public"]["target"] == 'sh -c "! nc -z -w 3 app.example.com 5432"'
