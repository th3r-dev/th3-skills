#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx>=1.1", "playwright>=1.40"]
# ///
"""Markdown -> house-style PDF (DOCX and HTML on request), all styled from assets/theme.css.

    uv run scripts/build_doc.py doc.md                      # -> "doc v1.2 - Update <ddmmyyyy>.pdf" beside doc.md
    uv run scripts/build_doc.py doc.md --formats pdf,docx   # add the editable Word copy
    uv run scripts/build_doc.py doc.md --prefix ACME --out dist --formats html,pdf,docx
    uv run scripts/build_doc.py doc.md --no-date            # -> "doc v1.2.pdf"
    uv run scripts/build_doc.py doc.md --version v2.0       # overrides front-matter `version`
    uv run scripts/build_doc.py doc.md --css layout.css     # extra stylesheet after the theme (HTML/PDF)
    uv run scripts/build_doc.py --selftest

The title block is a cover page, centered both ways; front-matter `cover: false` puts it at the top of page 1.
A version is optional: front-matter `version: vN.n` (or --version) goes into the file name, and the build
warns when the revision-history table has no row for it. Every `#` and `##` heading starts a new page,
except a `##` that directly follows its `#`.

Needs pandoc on PATH. PDF needs Chromium for playwright once: `uv run --with playwright playwright install chromium`.

Table rows whose first cell starts with [+] / [~] / [-] are highlighted as added / edited / removed
(removed is also struck through); the marker itself is removed from the output.
"""
import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path(__file__).resolve().parents[3]
H1, H2 = "Heading 1", "Heading 2"
FORMATS = {"html", "pdf", "docx"}
PREFIX_RE = re.compile(r"[\w.-]*")
CSS = ROOT / "assets" / "theme.css"
MARKS = {"+": "added", "~": "edited", "-": "removed"}
MARK_RE = re.compile(r"^\[([+~-])\]\s*")
VERSION_RE = re.compile(r"^v\d+\.\d+$")
A4_W, A4_H, MARGIN_X, MARGIN_Y = 210, 297, 20, 18


def tokens() -> dict[str, str]:
    return {k: v.strip() for k, v in re.findall(r"--([\w-]+):\s*([^;]+);", CSS.read_text(encoding="utf-8"))}


def first_font(stack: str) -> str:
    return stack.split(",")[0].strip().strip("'\"")


def pt(value: str) -> float:
    return float(value.removesuffix("pt"))


def hexcolor(value: str) -> str:
    return value.lstrip("#").upper()


def pandoc(*args: str) -> None:
    subprocess.run(["pandoc", "--columns=1", "--syntax-highlighting=none", *args], check=True)



def front_matter(text: str) -> dict[str, str]:
    rows = text.splitlines()
    if not rows or rows[0].strip() != "---":
        return {}
    end = next((i for i, line in enumerate(rows[1:], 1) if line.strip() in ("---", "...")), None)
    if end is None:
        return {}
    pairs = (line.split(":", 1) for line in rows[1:end] if ":" in line and not line.startswith((" ", "\t")))
    return {k.strip(): v.strip().strip("'\"") for k, v in pairs}


def doc_version(text: str, override: str | None) -> str | None:
    version = override or front_matter(text).get("version")
    if version is None:
        return None
    if not VERSION_RE.match(version):
        raise ValueError(f"version {version!r} is not vN.n, e.g. v1.0 or v2.3")
    return version


def has_cover(text: str) -> bool:
    return front_matter(text).get("cover", "true").lower() not in ("false", "no")


def in_revision_table(text: str, version: str) -> bool:
    return bool(re.search(rf"^\|\s*(\[[+~-]\]\s*)?{re.escape(version)}\s*\|", text, re.M))


def out_name(stem: str, prefix: str, version: str | None, today: dt.date | None) -> str:
    if not PREFIX_RE.fullmatch(prefix) or prefix.strip(".") == "" and prefix:
        raise ValueError(f"prefix {prefix!r} may hold only letters, digits, '.', '_' and '-'")
    name = (f"{prefix}_" if prefix else "") + stem
    if version:
        name += f" {version}"
    if today:
        name += f" - Update {today:%d%m%Y}"
    return name


def mark_html_rows(html: str) -> str:
    """<tr class="odd"><td>[+] x  ->  <tr class="odd added"><td>x"""
    pat = re.compile(r'<tr( class="([^"]*)")?>(\s*<td[^>]*>(?:\s*<p>)?)\[([+~-])\]\s*')
    return pat.sub(lambda m: f'<tr class="{((m[2] or "") + " " + MARKS[m[4]]).strip()}">{m[3]}', html)


def fill_columns(html: str) -> str:
    """pandoc sizes a grid table under 100% (table style and col widths); make it span the full text width"""
    def scale(group: re.Match) -> str:
        widths = [float(w) for w in re.findall(r'width: ([\d.]+)%', group[0])]
        total = sum(widths)
        if not total or abs(total - 100) < 0.5:
            return group[0]
        it = iter(widths)
        return re.sub(r'width: [\d.]+%', lambda _: f"width: {next(it) * 100 / total:.2f}%", group[0])
    html = re.sub(r'<table style="width:\s*[\d.]+%;?">', "<table>", html)
    return re.sub(r"<colgroup>.*?</colgroup>", scale, html, flags=re.S)


def build_html(src: Path, out: Path, extra_css: tuple[Path, ...] = ()) -> None:
    css = [arg for c in (CSS, *extra_css) for arg in ("--css", str(c))]
    pandoc(str(src), "-f", "markdown", "-t", "html5", "-s", "--embed-resources", *css,
           "--resource-path", str(src.parent), "-M", "lang=th", "-o", str(out))
    html = fill_columns(mark_html_rows(out.read_text(encoding="utf-8")))
    if not has_cover(src.read_text(encoding="utf-8")):
        html = html.replace("<body>", '<body class="no-cover">', 1)
    out.write_text(html, encoding="utf-8")


def build_pdf(html: Path, out: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("PDF needs playwright: run with `uv run`, or pass --formats docx")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html.as_uri())
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(out), format="A4", print_background=True, prefer_css_page_size=True)
        browser.close()



def set_fonts(style, face: str) -> None:
    from docx.oxml.ns import qn
    style.font.name = face
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.insert(0, fonts)
    for attr in list(fonts.attrib):
        if attr.lower().endswith("theme"):
            del fonts.attrib[attr]
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(k), face)


def set_bold(rpr) -> None:
    """bold for Latin (b) and for Thai, which Word draws as complex script (bCs)"""
    rpr.get_or_add_b()
    rpr.get_or_add_bCs()


def set_size(style, size: float) -> None:
    from docx.oxml.ns import qn
    from docx.shared import Pt
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    cs = rpr.find(qn("w:szCs"))
    if cs is None:
        cs = rpr.makeelement(qn("w:szCs"), {})
        rpr.find(qn("w:sz")).addnext(cs)
    cs.set(qn("w:val"), str(int(size * 2)))


def reference_docx(path: Path, t: dict[str, str]) -> Path:
    """pandoc's default reference.docx restyled from the theme tokens"""
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import RGBColor
    with open(path, "wb") as fh:
        subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], stdout=fh, check=True)
    doc = Document(str(path))
    if "Source Code" not in [st.name for st in doc.styles]:
        doc.styles.add_style("Source Code", WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles["Normal"]
    body, head, code = first_font(t["font-body"]), first_font(t["font-heading"]), first_font(t["font-code"])
    sizes = {"Normal": "size-body", "Body Text": "size-body", "First Paragraph": "size-body", "Compact": "size-body",
             "Title": "size-title", "Subtitle": "size-subtitle", "Author": "size-body", "Date": "size-body",
             H1: "size-h1", H2: "size-h2", "Heading 3": "size-h3",
             "Image Caption": "size-caption", "Table Caption": "size-caption",
             "Source Code": "size-code-block", "Verbatim Char": "size-code"}
    for st in doc.styles:
        if getattr(st, "font", None) is None:
            continue
        is_code = st.name in ("Source Code", "Verbatim Char")
        is_head = st.name.startswith("Heading") or st.name == "Title"
        set_fonts(st, code if is_code else head if is_head else body)
        if st.name in sizes:
            set_size(st, pt(t[sizes[st.name]]))
        if is_head or st.name == "Subtitle":
            set_bold(st.element.get_or_add_rPr())
            st.font.color.rgb = RGBColor.from_string(hexcolor(t["color-text"]))
        if st.name in ("Title", "Subtitle", "Author", "Date", "Image Caption"):
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if st.name in (H1, H2):
            st.paragraph_format.page_break_before = True
        if st.name == "Image Caption":
            st.font.italic = True
            st.font.color.rgb = RGBColor.from_string(hexcolor(t["color-caption"]))
    box_code_style(doc.styles["Source Code"], t)
    doc.save(str(path))
    return path


def shade(cell, fill: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tcpr = cell._tc.get_or_add_tcPr()
    for old in tcpr.findall(qn("w:shd")):
        tcpr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def strip_mark(cell) -> str | None:
    """remove a leading [+]/[~]/[-] from the cell; return the change name it carried"""
    for para in cell.paragraphs:
        runs = [r for r in para.runs if r.text]
        if not runs:
            continue
        text = "".join(r.text for r in runs)
        m = MARK_RE.match(text)
        if not m:
            return None
        cut = m.end()
        for r in runs:
            take = min(cut, len(r.text))
            r.text, cut = r.text[take:], cut - take
            if cut == 0:
                break
        return MARKS[m[1]]
    return None


def style_tables(doc, t: dict[str, str]) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    text_twips = int((A4_W - 2 * MARGIN_X) / 25.4 * 1440)
    fills = {name: hexcolor(t[f"color-{name}"]) for name in MARKS.values()}
    for table in doc.tables:
        tblpr = table._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{edge}")
            for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", hexcolor(t["color-rule"]))):
                e.set(qn(f"w:{k}"), v)
            borders.append(e)
        tblpr.append(borders)
        for old in tblpr.findall(qn("w:tblW")):
            tblpr.remove(old)
        width = OxmlElement("w:tblW"); width.set(qn("w:w"), "5000"); width.set(qn("w:type"), "pct")
        tblpr.append(width)
        cols = table._tbl.tblGrid.findall(qn("w:gridCol"))
        total = sum(int(c.get(qn("w:w"))) for c in cols) or 1
        for c in cols:
            c.set(qn("w:w"), str(int(int(c.get(qn("w:w"))) * text_twips / total)))
        for tcw in list(table._tbl.iter(qn("w:tcW"))):
            tcw.getparent().remove(tcw)
        has_header = bool(table._tbl.xpath(".//w:trPr/w:tblHeader"))
        for row in table.rows:
            trpr = row._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
            if trpr.find(qn("w:tblHeader")) is not None:
                for cell in row.cells:
                    shade(cell, hexcolor(t["color-header-bg"]))
                    for para in cell.paragraphs:
                        for r in para.runs:
                            set_bold(r._r.get_or_add_rPr())
                continue
            if not has_header:
                shade(row.cells[0], hexcolor(t["color-header-bg"]))
            change = strip_mark(row.cells[0])
            if change:
                for cell in row.cells:
                    shade(cell, fills[change])
                    if change == "removed":
                        for para in cell.paragraphs:
                            for r in para.runs:
                                r.font.strike = True


def box_code_style(style, t: dict[str, str]) -> None:
    """code blocks: bordered and shaded like the <pre> in theme.css"""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    ppr = style.element.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}")
        for k, v in (("val", "single"), ("sz", "4"), ("space", "4"), ("color", hexcolor(t["color-border"]))):
            e.set(qn(f"w:{k}"), v)
        border.append(e)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor(t["color-code-bg"]))
    before = {qn(f"w:{n}") for n in ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
                                       "widowControl", "numPr", "suppressLineNumbers")}
    at = max((i + 1 for i, c in enumerate(ppr) if c.tag in before), default=0)
    ppr.insert(at, shd)
    ppr.insert(at, border)


def keep_h2_with_h1(doc) -> None:
    """a ## right under its # stays on the #'s page"""
    from docx.oxml.ns import qn
    for para in doc.paragraphs:
        if para.style.name != H2:
            continue
        prev = para._p.getprevious()
        while prev is not None and prev.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd")):
            prev = prev.getprevious()
        if prev is not None and prev.tag == qn("w:p") and prev.xpath("string(./w:pPr/w:pStyle/@w:val)") == "Heading1":
            para.paragraph_format.page_break_before = False


def center_cover(doc) -> None:
    """close a section after the title block and center it vertically, so the title sits mid-page"""
    from copy import deepcopy
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    title_block = []
    for para in doc.paragraphs:
        if para.style.name not in ("Title", "Subtitle", "Author", "Date"):
            break
        title_block.append(para)
    if not title_block:
        return
    section = deepcopy(doc.sections[-1]._sectPr)
    for old in section.findall(qn("w:vAlign")):
        section.remove(old)
    align = OxmlElement("w:vAlign")
    align.set(qn("w:val"), "center")
    after = {qn(f"w:{n}") for n in ("noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid",
                                     "printerSettings", "sectPrChange")}
    at = next((i for i, child in enumerate(section) if child.tag in after), len(section))
    section.insert(at, align)
    title_block[-1]._p.get_or_add_pPr().append(section)


def build_docx(src: Path, out: Path, work: Path, t: dict[str, str]) -> None:
    from docx import Document
    from docx.shared import Mm, Pt
    ref = reference_docx(work / "reference.docx", t)
    pandoc(str(src), "-f", "markdown", "-t", "docx", "--reference-doc", str(ref),
           "--resource-path", str(src.parent), "-M", "lang=th", "-o", str(out))
    doc = Document(str(out))
    style_tables(doc, t)
    keep_h2_with_h1(doc)
    code_size = Pt(pt(t["size-code-block"]))
    for para in doc.paragraphs:
        if para.style.name == "Source Code":
            for run in para.runs:
                run.font.size = code_size
    for sec in doc.sections:
        sec.page_width, sec.page_height = Mm(A4_W), Mm(A4_H)
        sec.left_margin = sec.right_margin = Mm(MARGIN_X)
        sec.top_margin = sec.bottom_margin = Mm(MARGIN_Y)
    if has_cover(src.read_text(encoding="utf-8")):
        center_cover(doc)
    max_w = Mm(A4_W - 2 * MARGIN_X)
    for shape in doc.inline_shapes:
        if shape.width > max_w:
            shape.height, shape.width = int(shape.height * max_w / shape.width), max_w
    doc.save(str(out))


def selftest() -> None:
    doc = "---\ntitle: x\nversion: v1.2\n---\n\n| Version | d |\n|---|---|\n| [~] v1.2 | y |\n"
    assert front_matter(doc) == {"title": "x", "version": "v1.2"}
    assert doc_version(doc, None) == "v1.2" and doc_version(doc, "v2.0") == "v2.0"
    assert doc_version("# no front matter\n", None) is None
    assert has_cover(doc) and not has_cover("---\ncover: false\n---\n")
    assert front_matter("---\ntitle: x\n") == {} and front_matter("---\nversion: v2.0\n...\nbody") == {"version": "v2.0"}
    for bad in ("1.2", "v1", "v1.2.3", "V1.2"):
        try:
            doc_version("", bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert in_revision_table(doc, "v1.2") and not in_revision_table(doc, "v1.3")
    day = dt.date(2026, 12, 15)
    assert out_name("doc", "", "v1.2", day) == "doc v1.2 - Update 15122026"
    assert out_name("doc", "ACME", None, None) == "ACME_doc"
    for bad in ("../x", "a/b", "..", "a\\b"):
        try:
            out_name("doc", bad, None, None)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert mark_html_rows('<tr class="odd"><td>[+] a</td>') == '<tr class="odd added"><td>a</td>'
    cols = '<colgroup><col style="width: 31%" /><col style="width: 62%" /></colgroup>'
    assert fill_columns(cols) == '<colgroup><col style="width: 33.33%" /><col style="width: 66.67%" /></colgroup>'
    assert fill_columns('<table style="width:96%;">') == "<table>"
    assert fill_columns('<colgroup><col style="width: 40%" /><col style="width: 60%" /></colgroup>').count("40%") == 1
    print("selftest ok")


def local_path(path: Path) -> Path:
    """an input or output path must sit under the working directory or the installed skills"""
    resolved = path.resolve()
    if not any(resolved.is_relative_to(root) for root in (Path.cwd().resolve(), SKILLS)):
        sys.exit(f"{path}: outside the working directory and the skills folder")
    return resolved


def output_name(args, src: Path, text: str) -> str:
    try:
        version = doc_version(text, args.doc_version)
    except ValueError as err:
        sys.exit(str(err))
    if version and not in_revision_table(text, version):
        print(f"warning: no revision-history row for {version}", file=sys.stderr)
    try:
        return out_name(src.stem, args.prefix, version, None if args.no_date else dt.date.today())
    except ValueError as err:
        sys.exit(str(err))


def build(src: Path, out_dir: Path, name: str, formats: set[str], css: tuple[Path, ...]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if formats & {"html", "pdf"}:
            html = (out_dir if "html" in formats else work) / f"{name}.html"
            build_html(src, html, css)
            if "html" in formats:
                print(html)
            if "pdf" in formats:
                pdf = out_dir / f"{name}.pdf"
                build_pdf(html, pdf)
                print(pdf)
        if "docx" in formats:
            docx = out_dir / f"{name}.docx"
            build_docx(src, docx, work, tokens())
            print(docx)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", type=Path, nargs="?", help="Markdown source (front matter: title, subtitle, author, date, version)")
    ap.add_argument("--out", type=Path, help="output folder (default: beside the source)")
    ap.add_argument("--prefix", default="", help="file-name prefix, e.g. a client or system code")
    ap.add_argument("--no-date", action="store_true", help='omit " - Update <ddmmyyyy>" from the file name')
    ap.add_argument("--formats", default="pdf", help="comma list of html, pdf, docx (default: pdf; add docx only when asked)")
    ap.add_argument("--version", dest="doc_version", help="document version vN.n, overrides front-matter `version`")
    ap.add_argument("--selftest", action="store_true", help="check the version and file-name logic, then exit")
    ap.add_argument("--css", type=Path, action="append", default=[],
                    help="extra stylesheet loaded after theme.css, repeatable (HTML/PDF only)")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.src is None:
        ap.error("src is required")

    if not shutil.which("pandoc"):
        sys.exit("pandoc not found on PATH")
    src = local_path(args.src)
    formats = {f.strip() for f in args.formats.split(",") if f.strip()}
    if not formats <= FORMATS:
        sys.exit(f"unknown format: {', '.join(formats - FORMATS)}")
    out_dir = local_path(args.out or src.parent)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = output_name(args, src, src.read_text(encoding="utf-8"))
    build(src, out_dir, name, formats, tuple(local_path(c) for c in args.css))


if __name__ == "__main__":
    main()
