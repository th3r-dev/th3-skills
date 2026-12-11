#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf==1.28.2"]
# ///
"""Check a rendered system diagram before anyone looks at it.

    uv run check_diagram.py pdf  out/system-A2.pdf --paper A2
    uv run check_diagram.py png  out/system-A2.png --paper A2 --dpi 300
    uv run check_diagram.py text out/system.svg --min-font 9 --ban "\\bHealthy\\b" --ban "\\bv\\d+\\.\\d+\\.\\d+\\b"
    uv run check_diagram.py --selftest

Every command prints one line per check and exits 1 on any FAIL.
"""
import argparse
import re
import struct
import sys
import tempfile
import zlib
from pathlib import Path

PAPER_MM = {"A0": (1189, 841), "A1": (841, 594), "A2": (594, 420), "A3": (420, 297), "A4": (297, 210)}
MM_PER_PT = 25.4 / 72
TOLERANCE_MM = 1.0
FONT = re.compile(r"font-size\s*[:=]\s*[\"']?\s*([\d.]+)\s*(px|pt)?", re.I)
TEXT_NODE = re.compile(r">([^<>]+)<")


def paper_size(name, orientation):
    long, short = PAPER_MM[name.upper()]
    return (long, short) if orientation == "landscape" else (short, long)


def local_file(name):
    path = Path(name).resolve()
    if not path.is_relative_to(Path.cwd().resolve()):
        raise SystemExit(f"{name}: outside the working directory")
    return path


def check_pdf(path, paper, orientation):
    import pymupdf

    doc = pymupdf.open(path)
    want = paper_size(paper, orientation)
    results = [("one page", doc.page_count == 1, f"{doc.page_count} page(s)")]
    rect = doc[0].mediabox
    got = (round(rect.width * MM_PER_PT, 1), round(rect.height * MM_PER_PT, 1))
    fits = abs(got[0] - want[0]) <= TOLERANCE_MM and abs(got[1] - want[1]) <= TOLERANCE_MM
    results.append((f"{paper} {orientation}", fits, f"{got[0]} x {got[1]} mm, want {want[0]} x {want[1]}"))
    results.append(("vector text", bool(doc[0].get_text().strip()), "text layer present" if doc[0].get_text().strip() else "no text layer: printed as outlines or a bitmap"))
    return results


def png_info(path):
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    dpi, pos = None, 8
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"pHYs":
            ppu_x, _, unit = struct.unpack(">IIB", data[pos + 8:pos + 17])
            dpi = round(ppu_x * 0.0254) if unit == 1 else None
        if kind in (b"pHYs", b"IDAT"):
            break
        pos += 12 + length
    return width, height, dpi


def check_png(path, paper, orientation, dpi):
    width, height, got_dpi = png_info(path)
    mm_w, mm_h = paper_size(paper, orientation)
    want = (round(mm_w / 25.4 * dpi), round(mm_h / 25.4 * dpi))
    size_ok = abs(width - want[0]) <= 2 and abs(height - want[1]) <= 2
    return [
        (f"{paper} at {dpi} dpi", size_ok, f"{width} x {height} px, want {want[0]} x {want[1]}"),
        ("dpi stamped", got_dpi == dpi, f"pHYs says {got_dpi}"),
    ]


def check_text(path, min_font, bans):
    source = Path(path).read_text(encoding="utf-8")
    results = []
    if min_font:
        sizes = [float(n) * (0.75 if (u or "px").lower() == "px" else 1) for n, u in FONT.findall(source)]
        small = sorted({s for s in sizes if s < min_font})
        results.append((f"fonts >= {min_font} pt", not small, f"smallest {min(sizes):g} pt" if sizes and not small else f"too small: {small}" if small else "no font-size found"))
    text = " ".join(TEXT_NODE.findall(source))
    for pattern in bans:
        hit = re.search(pattern, text)
        results.append((f"no /{pattern}/", hit is None, f"found {hit.group(0)!r}" if hit else "absent"))
    return results


def report(results):
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<24} {detail}")
    return 0 if all(ok for _, ok, _ in results) else 1


def write_png(path, width, height, dpi):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    ppm = round(dpi / 0.0254)
    raw = b"".join(b"\x00" + b"\xff" * width for _ in range(height))
    Path(path).write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + chunk(b"pHYs", struct.pack(">IIB", ppm, ppm, 1))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def selftest():
    import pymupdf

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        a2 = paper_size("A2", "landscape")
        doc = pymupdf.open()
        page = doc.new_page(width=a2[0] / MM_PER_PT, height=a2[1] / MM_PER_PT)
        page.insert_text((72, 72), "Edge")
        doc.save(tmp / "a2.pdf")
        assert all(ok for _, ok, _ in check_pdf(tmp / "a2.pdf", "A2", "landscape"))
        assert not all(ok for _, ok, _ in check_pdf(tmp / "a2.pdf", "A3", "landscape"))

        write_png(tmp / "a4.png", 2480, 3508, 300)
        assert png_info(tmp / "a4.png") == (2480, 3508, 300)
        assert all(ok for _, ok, _ in check_png(tmp / "a4.png", "A4", "portrait", 300))
        assert not all(ok for _, ok, _ in check_png(tmp / "a4.png", "A2", "landscape", 300))

        (tmp / "d.svg").write_text('<svg><text font-size="16">Gateway</text><text style="font-size:8pt">Healthy</text></svg>', encoding="utf-8")
        results = dict((n, ok) for n, ok, _ in check_text(tmp / "d.svg", 9, [r"\bHealthy\b", r"\bDown\b"]))
        assert results == {"fonts >= 9 pt": False, r"no /\bHealthy\b/": False, r"no /\bDown\b/": True}
    print("selftest OK")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--selftest", action="store_true")
    sub = parser.add_subparsers(dest="cmd")
    for name in ("pdf", "png"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--paper", default="A2", choices=sorted(PAPER_MM))
        p.add_argument("--orientation", default="landscape", choices=("landscape", "portrait"))
        if name == "png":
            p.add_argument("--dpi", type=int, default=300)
    t = sub.add_parser("text")
    t.add_argument("file")
    t.add_argument("--min-font", type=float, default=0)
    t.add_argument("--ban", action="append", default=[])
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.cmd == "pdf":
        return report(check_pdf(local_file(args.file), args.paper, args.orientation))
    if args.cmd == "png":
        return report(check_png(local_file(args.file), args.paper, args.orientation, args.dpi))
    if args.cmd == "text":
        return report(check_text(local_file(args.file), args.min_font, args.ban))
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
