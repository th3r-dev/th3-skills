#!/usr/bin/env python3
"""House-style draw.io board for system diagrams, written from code.

    import drawio_kit as K
    b = K.Board("Shop System Diagram", version="1.0.0", updated="11/12/2026")
    b.bar(320, 158, 1660, "203.0.113.10 · Hostname: web-01", K.AMBER)
    g = b.group(320, 175, 1660, 400, "k3s single node", K.GREEN)
    a = b.node(340, 220, 290, 110, "Traefik", "3.7 · ingress", "Port: 80, 443")
    c = b.node(700, 220, 290, 110, "api", "Port: 3000")
    b.edge(a, c, "80")
    b.save("out/shop.drawio")

    uv run --no-project python drawio_kit.py --selftest

A2 landscape board (2336 x 1654 px), white, Helvetica; title bold 35 px underlined and centred, then
`Version x.y.z Update dd/mm/yyyy` 18 px underlined, so network-diagram's drawio_board.py can list,
clone and export it. Nodes: bold name, then one line per fact. Edges: orthogonal, 1 px black, classic
arrowhead, label on a white background.
"""
import argparse
import base64
import html
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

A2 = (2336, 1654)
FONT = "fontFamily=Helvetica;"
GREEN, GREY, AMBER, MAGENTA, BLUE = "#00CC66", "#999999", "#F2A900", "#CC0099", "#0050EF"
USER = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;"
SERVER = "image;points=[];aspect=fixed;html=1;shadow=0;dashed=0;image=img/lib/allied_telesis/computer_and_terminals/Server_Desktop.svg;"
FIREWALL = "image;html=1;image=img/lib/clip_art/networking/Firewall_02_128x128.png;"
CLOUD = "ellipse;shape=cloud;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;"
VERSION_RE = re.compile(r"Version\s+(\d+(?:\.\d+)+)\s+Update\s+(\d{2})/(\d{2})/(\d{4})")


def esc(s):
    return html.escape(s, quote=True)


def label(name, *lines, size=20, small=13):
    body = f'<b style="font-size:{size}px">{html.escape(name)}</b>'
    for line in lines:
        body += f'<br><span style="font-size:{small}px">{html.escape(line)}</span>'
    return body


class Board:
    def __init__(self, title, version, updated, size=A2):
        self.w, self.h = size
        self.cells = []
        self.next_id = 2
        self.text(0, 18, self.w, 50, title, size=35, bold=True, align="center", underline=True)
        self.text(0, 70, self.w, 28, f"Version {version} Update {updated}", size=18, align="center", color="#000033", underline=True)

    def _id(self):
        self.next_id += 1
        return f"c{self.next_id}"

    def vertex(self, x, y, w, h, value, style):
        i = self._id()
        self.cells.append(f'<mxCell id="{i}" value="{esc(value)}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    def text(self, x, y, w, h, value, size=13, bold=False, align="left", color="#000000", underline=False):
        style = (f"text;html=1;{FONT}fontSize={size};align={align};verticalAlign=middle;whiteSpace=wrap;fontColor={color};"
                 f"fontStyle={(1 if bold else 0) + (4 if underline else 0)};")
        return self.vertex(x, y, w, h, value, style)

    def node(self, x, y, w, h, name, *lines, size=20, small=13, stroke="#000000", dashed=False):
        style = (f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;{FONT}fillColor=#FFFFFF;strokeColor={stroke};"
                 f"verticalAlign=middle;align=center;spacing=4;{'dashed=1;' if dashed else ''}")
        return self.vertex(x, y, w, h, label(name, *lines, size=size, small=small), style)

    def group(self, x, y, w, h, title, color, size=18, align="left"):
        style = (f"rounded=0;whiteSpace=wrap;html=1;{FONT}fillColor=none;dashed=1;strokeColor={color};strokeWidth=2;"
                 f"verticalAlign=top;align={align};spacingLeft=10;spacingRight=10;spacingTop=4;fontSize={size};fontStyle=1;fontColor=#000033;")
        return self.vertex(x, y, w, h, esc(title), style)

    def bar(self, x, y, w, caption, color):
        self.text(x, y - 26, w, 24, caption, size=14, bold=True)
        return self.vertex(x, y, w, 8, "", f"rounded=0;fillColor={color};strokeColor=none;")

    def icon(self, x, y, w, h, style=None, file=None):
        if file:
            data = base64.b64encode(Path(file).read_bytes()).decode()
            kind = "svg+xml" if str(file).endswith(".svg") else "png"
            style = f"shape=image;html=1;imageAspect=1;aspect=fixed;image=data:image/{kind},{data};"
        return self.vertex(x, y, w, h, "", style)

    def edge(self, src, dst, text="", points=(), exit_=None, entry=None, dashed=False):
        i = self._id()
        style = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;{FONT}endArrow=classic;strokeWidth=1;fontSize=13;"
                 f"labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}")
        if exit_:
            style += f"exitX={exit_[0]};exitY={exit_[1]};exitDx=0;exitDy=0;"
        if entry:
            style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points)
        geo = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cells.append(f'<mxCell id="{i}" value="{esc(text)}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
                          f'<mxGeometry relative="1" as="geometry">{geo}</mxGeometry></mxCell>')
        return i

    def xml(self, name="Page-1"):
        return (f'<mxfile host="drawio_kit.py"><diagram id="board" name="{esc(name)}">'
                f'<mxGraphModel dx="0" dy="0" grid="0" gridSize="10" guides="1" page="1" pageScale="1" '
                f'pageWidth="{self.w}" pageHeight="{self.h}" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel></diagram></mxfile>")

    def save(self, path, name="Page-1"):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.xml(name), encoding="utf-8")
        return path


def selftest():
    b = Board("Sample System Diagram", version="1.0.0", updated="11/12/2026")
    b.bar(320, 158, 1660, "203.0.113.10 · Hostname: web-01", AMBER)
    b.group(320, 175, 1660, 400, "k3s single node", GREEN)
    a = b.node(340, 220, 290, 110, "Traefik", "3.7 · ingress", "Port: 80, 443")
    c = b.node(700, 220, 290, 110, "api & <worker>", "Port: 3000")
    b.icon(40, 40, 30, 60, USER)
    e = b.edge(a, c, "80", exit_=(1, 0.5), entry=(0, 0.5))
    with tempfile.TemporaryDirectory() as tmp:
        root = ET.parse(b.save(Path(tmp) / "s.drawio")).getroot()
    model = root.find("./diagram/mxGraphModel")
    assert (model.get("pageWidth"), model.get("pageHeight")) == ("2336", "1654")
    cells = {c.get("id"): c for c in model.iter("mxCell")}
    assert cells[e].get("source") == a and cells[e].get("target") == c
    assert "&lt;worker&gt;" in cells[c].get("value")
    values = " ".join(c.get("value") or "" for c in cells.values())
    assert VERSION_RE.search(values).groups() == ("1.0.0", "11", "12", "2026")
    assert values.count("System Diagram") == 1
    print("selftest OK")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--selftest", action="store_true")
    if parser.parse_args().selftest:
        sys.exit(selftest())
    parser.print_help()
