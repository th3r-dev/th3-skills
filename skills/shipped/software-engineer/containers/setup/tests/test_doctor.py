import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import doctor


def test_selftest():
    doctor.selftest()


def test_every_tool_has_an_install_hint_per_os():
    for name, _, _, install in doctor.TOOLS:
        assert set(install) == {"Darwin", "Linux", "Windows"}, name
