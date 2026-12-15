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
