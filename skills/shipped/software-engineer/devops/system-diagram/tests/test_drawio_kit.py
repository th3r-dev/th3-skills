import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
K = pytest.importorskip("drawio_kit")


def test_selftest_passes():
    assert K.selftest() == 0


def test_board_is_one_a2_tile_with_version_label(tmp_path):
    b = K.Board("Demo System Diagram", version="2.3.4", updated="01/02/2027")
    root = ET.parse(b.save(tmp_path / "d.drawio")).getroot()
    model = root.find("./diagram/mxGraphModel")
    assert (model.get("pageWidth"), model.get("pageHeight")) == ("2336", "1654")
    values = " ".join(c.get("value") or "" for c in model.iter("mxCell"))
    assert K.VERSION_RE.search(values).groups() == ("2.3.4", "01", "02", "2027")


def test_edge_waypoints_and_dashed(tmp_path):
    b = K.Board("Demo System Diagram", version="1.0.0", updated="01/01/2027")
    a = b.node(0, 0, 100, 50, "a")
    c = b.node(300, 200, 100, 50, "c")
    e = b.edge(a, c, "443", points=[(50, 120), (350, 120)], dashed=True)
    model = ET.parse(b.save(tmp_path / "d.drawio")).getroot().find("./diagram/mxGraphModel")
    cell = next(x for x in model.iter("mxCell") if x.get("id") == e)
    assert "dashed=1" in cell.get("style")
    assert [(p.get("x"), p.get("y")) for p in cell.iter("mxPoint")] == [("50", "120"), ("350", "120")]


def test_icon_from_file_is_embedded(tmp_path):
    png = tmp_path / "i.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n")
    b = K.Board("Demo System Diagram", version="1.0.0", updated="01/01/2027")
    i = b.icon(0, 0, 20, 20, file=png)
    model = ET.parse(b.save(tmp_path / "d.drawio")).getroot().find("./diagram/mxGraphModel")
    style = next(x for x in model.iter("mxCell") if x.get("id") == i).get("style")
    assert "data:image/png," in style
