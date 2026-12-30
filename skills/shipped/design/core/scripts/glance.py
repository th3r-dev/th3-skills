# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.62.0"]
# ///
"""Page bench: how much a screen leans on reading, and the slop and access faults a script can see.

For each URL and width it saves a normal and a text-redacted screenshot (every letter and digit a block), and counts what is read
instead of seen: visible words (Thai is split by dictionary and divided by 1.4, the
ratio measured on 20 label pairs, so one budget fits both languages), words above the fold, explainer blocks (a non-control element
with 9 or more words of its own text) and the longest control label. The redacted shot goes to a
fresh critic for the glance test (references/see-first.md).

It also lists findings by id (references/taste.md, interface-quality.md): gradient-bg, glass,
glow, purple-accent, emoji, stock-copy, radius-scale, unlabeled, contrast, tap-size, focus,
overflow; and from actions.md and page-structure.md: boxed-nav, box-crowd, instant-press,
empty-side; and from design-system.md: nav-texture, odd-corner. Each is a fault to fix or to waive in writing.

Run:
  uv run --script glance.py --out <dir> <url> [<url> ...] [--widths 390,820,1440] [--wait 1500] [--waive id,id]
  uv run --script glance.py --selftest
<dir> may sit in the working folder or the system temp folder; for a scratchpad, run from it with the
page as an absolute path, so a bench never writes into the repo. Writes <dir>/glance.toon and <dir>/<n>-<width>{,-blur}.png.
glance.toon says when it was taken, so verify_design.py sees a second run even when the numbers are the same. Exit 1 when
a view goes over budget or has a finding not listed in --waive (ids, comma separated).
"""
import argparse
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

BUDGET = {"explainers": 0, "fold_words": 40, "longest_label": 3}

MEASURE = """() => {
  const seen = (el) => {
    const s = getComputedStyle(el);
    if (s.visibility === "hidden" || s.display === "none" || Number(s.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };
  const thai = /[\\u0e00-\\u0e7f]+/gu, segment = new Intl.Segmenter("th", { granularity: "word" });
  const perEnglishWord = 1.4;
  const thaiWords = (t) => {
    const n = (t.match(thai) || []).reduce((sum, run) => sum + [...segment.segment(run)].filter((s) => s.isWordLike).length, 0);
    return n && Math.max(1, Math.floor(n / perEnglishWord));
  };
  const words = (t) => thaiWords(t) + (t.replace(thai, " ").match(/[\\p{L}\\p{N}][\\p{L}\\p{N}'’.-]*/gu) || []).length;
  const own = (el) => [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(" ");
  const controls = "button, a, label, summary, [role=button], [role=tab], [role=link], select, option";
  let total = 0, fold = 0, explainers = [], longest = 0, longestText = "";
  const H = innerHeight;
  for (const el of document.body.querySelectorAll("*")) {
    if (el.closest("script, style, noscript, template, [hidden], [aria-hidden=true]") || !seen(el)) continue;
    const n = words(own(el));
    if (!n) continue;
    total += n;
    if (el.getBoundingClientRect().top < H) fold += n;
    const control = el.closest(controls);
    if (control) {
      const c = words(control.innerText || "");
      if (c > longest) { longest = c; longestText = (control.innerText || "").trim().slice(0, 60); }
    } else if (!el.closest("h1, h2, h3, h4, pre, code, kbd, input, textarea") && words(el.innerText || "") >= 9 && n >= 3) {
      explainers.push((el.innerText || "").trim().replace(/\\s+/g, " ").slice(0, 80));
    }
  }
  return { words: total, fold_words: fold, explainers: explainers.length, longest_label: longest,
           longest_text: longestText, explainer_samples: explainers.slice(0, 5) };
}"""

SLOP = r"""() => {
  const out = [];
  const add = (id, el, note) => {
    const tag = el ? el.tagName.toLowerCase() + (el.id ? "#" + el.id : el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/)[0] : "") : "page";
    if (!out.some((f) => f.id === id && f.where === tag)) out.push({ id, where: tag, note: (note || "").slice(0, 70) });
  };
  const seen = (el) => {
    const s = getComputedStyle(el);
    if (s.visibility === "hidden" || s.display === "none" || Number(s.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };
  const rgb = (c) => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : null; };
  const hsl = ([r, g, b]) => {
    r /= 255; g /= 255; b /= 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
    if (!d) return [0, 0, l];
    const s = d / (1 - Math.abs(2 * l - 1));
    const h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [(h * 60 + 360) % 360, s, l];
  };
  const lum = ([r, g, b]) => [r, g, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; })
    .reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  const backdrop = (el) => {
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== "none") return null;
      const c = rgb(s.backgroundColor);
      if (c && (c.length < 4 || c[3] > 0.95)) return c.slice(0, 3);
    }
    return [255, 255, 255];
  };
  const area = innerWidth * innerHeight;
  const radii = new Set();
  const stock = /\b(welcome back|elevate|unlock the|seamless|effortless|world-class|supercharge|revolutioni[sz]e|join thousands|get started today|lorem ipsum|sample text|next-gen|cutting-edge|game-changer)\b/i;
  const pictograph = /\p{Extended_Pictographic}/u;
  for (const el of [document.body, ...document.body.querySelectorAll("*")]) {
    if (el.closest("script, style, noscript, template, svg") || !seen(el)) continue;
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (/gradient\(/.test(s.backgroundImage) && r.width * r.height > area * 0.2) add("gradient-bg", el, s.backgroundImage);
    if (s.backdropFilter && s.backdropFilter !== "none") add("glass", el, s.backdropFilter);
    if (/\d+px \d+px (2[4-9]|[3-9]\d|\d{3})px/.test(s.boxShadow) && /rgba?\((?!0, 0, 0)/.test(s.boxShadow)) add("glow", el, s.boxShadow);
    if (s.textShadow !== "none") add("glow", el, "text-shadow");
    const rad = parseFloat(s.borderTopLeftRadius);
    if (rad > 0 && rad < 999 && r.width > 24 && r.height > 24) radii.add(Math.round(rad));
    const own = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(" ");
    if (pictograph.test(own)) add("emoji", el, own.trim());
    if (stock.test(own)) add("stock-copy", el, own.trim());
    const pressable = el.matches("button, a, [role=button], input[type=submit], input[type=button]");
    if (pressable) {
      const bg = rgb(s.backgroundColor);
      for (const c of [bg && bg[3] !== 0 ? bg : null, rgb(s.color)]) {
        if (!c) continue;
        const [h, sat, l] = hsl(c);
        if (h >= 245 && h <= 295 && sat > 0.35 && l > 0.2 && l < 0.85) { add("purple-accent", el, s.backgroundColor); break; }
      }
      if (innerWidth < 600 && (r.height < 44 || r.width < 44) && !el.closest("p, li") ) add("tap-size", el, `${Math.round(r.width)}x${Math.round(r.height)}`);
    }
    if (el.matches("input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea")) {
      const named = el.labels?.length || el.getAttribute("aria-label") || el.getAttribute("aria-labelledby") || el.title;
      if (!named) add("unlabeled", el, el.placeholder ? "placeholder only: " + el.placeholder : el.name || el.type);
    }
    if (own.trim() && !el.closest("[aria-hidden=true]")) {
      const bg = backdrop(el), fg = rgb(s.color);
      if (bg && fg && (fg.length < 4 || fg[3] > 0.95)) {
        const a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        const large = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700);
        if (ratio < (large ? 3 : 4.5)) add("contrast", el, `${ratio.toFixed(2)}:1 ${own.trim()}`);
      }
    }
  }
  if (radii.size > 3) add("radius-scale", null, [...radii].sort((a, b) => a - b).join("/") + " px");
  if (document.documentElement.scrollWidth > innerWidth + 1) add("overflow", null, `${document.documentElement.scrollWidth}px wide`);
  const inkOf = (s) => ["Top", "Right", "Bottom", "Left"].filter((k) => {
    const c = rgb(s["border" + k + "Color"]);
    return parseFloat(s["border" + k + "Width"]) > 0 && s["border" + k + "Style"] !== "none" && c && c[3] !== 0;
  }).length;
  const filled = (s) => { const c = rgb(s.backgroundColor); return s.backgroundImage !== "none" || (c && c[3] !== 0); };
  const actions = [...document.querySelectorAll("button, a[href], [role=button], input[type=submit]")]
    .filter((el) => seen(el) && !el.closest("nav, [role=toolbar], [role=tablist], [role=radiogroup], [role=menu]"))
    .map((el) => ({ el, s: getComputedStyle(el), r: el.getBoundingClientRect() }))
    .filter(({ r }) => r.height <= 96 && r.width <= Math.max(360, innerWidth * 0.95));
  const boxed = actions.filter(({ s }) => inkOf(s) === 4 || filled(s)).sort((a, b) => a.r.top - b.r.top);
  for (const { el, s } of boxed) if (el.matches("a") && !filled(s)) add("boxed-nav", el, (el.innerText || "").trim());
  for (const { el, s } of actions) {
    const corners = ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map((k) => s["border" + k + "Radius"]);
    if (new Set(corners).size > 1) add("odd-corner", el, corners.join(" "));
  }
  for (const el of document.querySelectorAll("header, nav, [role=banner]")) {
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (seen(el) && r.height < 200 && r.top < 100 && s.backgroundImage !== "none") add("nav-texture", el, s.backgroundImage);
  }
  const crowd = boxed.map((b) => boxed.filter((o) => o.r.top >= b.r.top && o.r.bottom <= b.r.top + innerHeight).length);
  const most = Math.max(0, ...crowd);
  if (most > 4) add("box-crowd", null, `${most} boxed actions in one screenful`);
  const still = boxed.filter(({ s }) => s.transitionDuration.split(",").every((d) => parseFloat(d) === 0) && s.animationName === "none");
  if (still.length) add("instant-press", still[0].el, `${still.length} of ${boxed.length} boxed actions change with no transition`);
  if (innerWidth >= 1000) {
    const boxes = [];
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const p = walk.currentNode.parentElement;
      if (!walk.currentNode.textContent.trim() || !p || p.closest("script, style, footer") || !seen(p)) continue;
      const range = document.createRange(); range.selectNodeContents(walk.currentNode);
      boxes.push(...range.getClientRects());
    }
    for (const el of document.querySelectorAll("img, svg, video, canvas, input, select, textarea, iframe"))
      if (seen(el) && !el.closest("footer")) boxes.push(el.getBoundingClientRect());
    for (const { r } of boxed) boxes.push(r);
    const step = 8;
    let run = 0, stacked = false, worst = 0;
    for (let y = 0; y < innerHeight; y += step) {
      const row = boxes.filter((b) => b.top < y + step && b.bottom > y);
      if (row.some((b) => b.right > innerWidth * 0.55)) { run = 0; stacked = false; continue; }
      run += step;
      stacked = stacked || row.length > 0;
      if (stacked) worst = Math.max(worst, run);
    }
    if (worst >= innerHeight * 0.25) add("empty-side", null, `right half empty for ${Math.round(100 * worst / innerHeight)}% of the first screen`);
  }
  return out;
}"""

FOCUS = """() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const s = getComputedStyle(el);
  const ring = (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== "none";
  return { ring, sig: s.outlineStyle + s.outlineWidth + s.boxShadow + s.borderColor + s.backgroundColor,
           where: el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") };
}"""


def focus_findings(page, limit=12):
    found = []
    for _ in range(limit):
        page.keyboard.press("Tab")
        state = page.evaluate(FOCUS)
        if not state:
            break
        if not state["ring"] and all(f["where"] != state["where"] for f in found):
            found.append({"id": "focus", "where": state["where"], "note": "no outline or ring on keyboard focus"})
    return found


REDACT = """() => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walk.nextNode()) nodes.push(walk.currentNode);
  for (const n of nodes) {
    if (n.parentElement && n.parentElement.closest("script, style")) continue;
    n.textContent = n.textContent.replace(/[\\p{L}\\p{N}\\p{M}]/gu, "\u2586");
  }
  for (const el of document.querySelectorAll("input, textarea")) { el.value = ""; el.placeholder = ""; }
  const s = document.createElement("style");
  s.textContent = "* { filter: none; text-shadow: none !important; } body * { letter-spacing: 0 !important; }";
  document.head.append(s);
}"""


def toon_value(v):
    s = " ".join(str(v).split())
    return '"' + s.replace('"', "'") + '"' if any(c in s for c in ',:"') else s


def to_toon(rows, budget):
    keys = ["view", "width", "words", "fold_words", "explainers", "longest_label", "findings", "over"]
    out = [f"taken: {datetime.now().isoformat()}", "budget:"] + [f"  {k}: {v}" for k, v in budget.items()]
    out.append(f"views[{len(rows)}]{{{','.join(keys)}}}:")
    out += ["  " + ",".join(toon_value(r[k]) for k in keys) for r in rows]
    samples = [(r["view"], r["width"], s) for r in rows for s in r["explainer_samples"]]
    out.append(f"explainer_samples[{len(samples)}]{{view,width,text}}:")
    out += ["  " + ",".join(toon_value(x) for x in s) for s in samples]
    found = [(r["view"], r["width"], f["id"], f["where"], f["note"]) for r in rows for f in r["found"]]
    out.append(f"findings[{len(found)}]{{view,width,id,where,note}}:")
    out += ["  " + ",".join(toon_value(x) for x in f) for f in found]
    return "\n".join(out) + "\n"


def over(row, budget, waive):
    hits = [k for k, limit in budget.items() if row[k] > limit]
    return hits + sorted({f["id"] for f in row["found"]} - waive)


def measure(urls, widths, out, wait, waive=frozenset()):
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for i, url in enumerate(urls, 1):
            for w in widths:
                page = browser.new_page(viewport={"width": w, "height": 844 if w < 600 else 800})
                page.goto(url, wait_until="networkidle")
                page.wait_for_timeout(wait)
                stats = page.evaluate(MEASURE)
                found = page.evaluate(SLOP)
                page.screenshot(path=str(out / f"{i}-{w}.png"), full_page=True)
                page.evaluate(REDACT)
                page.wait_for_timeout(100)
                page.screenshot(path=str(out / f"{i}-{w}-blur.png"), full_page=True)
                found += [f for f in focus_findings(page) if f not in found]
                page.close()
                row = {"view": url, "width": w, **stats, "found": found, "findings": len(found)}
                row["over"] = "|".join(over(row, BUDGET, waive)) or "-"
                rows.append(row)
        browser.close()
    (out / "glance.toon").write_text(to_toon(rows, BUDGET), encoding="utf-8")
    return rows


def out_bases():
    return sorted({os.path.realpath(os.getcwd()), os.path.realpath(tempfile.gettempdir())})


def allowed_out(path):
    full = os.path.realpath(path)
    if any(full == base or full.startswith(base + os.sep) for base in out_bases()):
        return Path(full)
    return None


def selftest():
    row = {"view": "/a", "width": 390, "words": 1, "fold_words": 1, "explainers": 1, "longest_label": 1, "findings": 1, "over": "-",
           "explainer_samples": ["one\ntwo: three"], "found": [{"id": "stock-copy", "where": "p", "note": "welcome\nback: now"}]}
    lines = to_toon([row], BUDGET).splitlines()
    assert lines[0].startswith("taken: "), "two benches with the same numbers must still differ"
    assert all(line.startswith(("  ", "taken: ", "budget:", "views[", "explainer_samples[", "findings[")) for line in lines), lines
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        wordy = d / "wordy.html"
        wordy.write_text("<h1>Printer</h1><p>Press the button below to start scanning your network for printers now.</p>"
                         "<button style='padding:14px;transition:scale .1s'>Scan the whole network again now</button><p hidden>hidden words do not count here at all ok</p>")
        quiet = d / "quiet.html"
        quiet.write_text("<h1>Printer</h1><button aria-label='Scan the network' style='width:48px;height:48px;transition:scale .1s'>⟳</button><span>78%</span>")
        slop = d / "slop.html"
        slop.write_text("<style>body{margin:0;background:linear-gradient(135deg,#6d28d9,#db2777);min-height:100vh}"
                        ".card{backdrop-filter:blur(12px);border-radius:24px;padding:20px;color:#fff}"
                        "button{background:#7c3aed;color:#fff;border-radius:999px;outline:none}"
                        "input{border-radius:10px;width:300px} .hint{color:#bbb;background:#fff}</style>"
                        "<div class=card><h2>Welcome back \U0001F44B</h2><input placeholder=Email>"
                        "<p class=hint>Forgot</p><button>Sign in</button></div>"
                        "<div style='width:900px;height:4px;border-radius:6px;background:#000'></div>")
        thai = d / "thai.html"
        thai.write_text("<meta charset=utf-8><h1>เครื่องพิมพ์</h1><button style='padding:14px;transition:scale .1s'>เริ่มต้นใช้งาน</button>", encoding="utf-8")
        boxes = d / "boxes.html"
        boxes.write_text("<style>body{margin:40px}a,button{display:inline-block;padding:14px;border:2px solid #111;background:none;color:#111}</style>"
                         "<header style='background:linear-gradient(#421,#210)'>Menu</header><h1>Sent</h1><a href='#w' style='border-radius:3px 3px 40px 3px'>All work</a>" + "<p><button>Save</button></p>" * 5)
        forms = d / "forms.html"
        forms.write_text("<style>body{margin:40px}main{display:grid;grid-template-columns:1fr 1fr;gap:40px}button{padding:14px;transition:scale .1s}"
                         "svg{width:100%;height:600px}</style><main><div><h1>Sent</h1><a href='#w'>All work</a><p><button>Save</button></p></div><svg></svg></main>")
        bad, good = measure([boxes.as_uri(), forms.as_uri()], [1440], d / "wide", 0)
        assert {"boxed-nav", "box-crowd", "instant-press", "empty-side", "nav-texture", "odd-corner"} <= {f["id"] for f in bad["found"]}, bad["found"]
        assert good["found"] == [], good["found"]
        still, moved = d / "still.html", d / "moved.html"
        panel = "<body{}><h1>Open panel</h1><button style='padding:14px'>Save</button>"
        still.write_text(panel.format(""))
        moved.write_text(panel.format(" onclick='this.textContent=0' onkeydown='this.textContent=0'"))
        measure([still.as_uri(), moved.as_uri()], [820], d / "touch", 0)
        assert (d / "touch" / "1-820.png").read_bytes() == (d / "touch" / "2-820.png").read_bytes(), "the picture was taken after a key or a click"
        rows = measure([wordy.as_uri(), quiet.as_uri(), slop.as_uri(), thai.as_uri()], [390], d / "out", 0, frozenset({"contrast"}))
        a, b, c, t = rows
        assert (t["words"], t["longest_label"], t["over"]) == (3, 2, "-"), t
        assert a["explainers"] == 1 and a["longest_label"] == 6 and a["over"] == "explainers|longest_label", a
        assert b["explainers"] == 0 and b["longest_label"] == 0 and b["over"] == "-", b
        assert a["words"] > b["words"]
        ids = {f["id"] for f in c["found"]}
        want = {"gradient-bg", "glass", "purple-accent", "emoji", "stock-copy", "unlabeled", "contrast", "tap-size", "focus", "overflow"}
        assert want <= ids, want - ids
        assert "contrast" not in c["over"] and "glass" in c["over"], c["over"]
        toon = (d / "out" / "glance.toon").read_text()
        assert "views[4]{view,width,words,fold_words,explainers,longest_label,findings,over}:" in toon, toon
        assert "findings[" in toon and "stock-copy" in toon
        assert (d / "out" / "1-390-blur.png").stat().st_size > 0
    assert allowed_out(os.path.join(tempfile.gettempdir(), "bench")) == Path(os.path.realpath(tempfile.gettempdir())) / "bench"
    assert allowed_out(os.path.join(os.getcwd(), "bench")).name == "bench"
    assert allowed_out("/etc/bench") is None
    print("selftest ok")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--widths", default="390,820,1440")
    ap.add_argument("--wait", type=int, default=1500)
    ap.add_argument("--waive", default="", help="finding ids judged false here, each with its reason in the report")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return 0
    if not a.urls or not a.out:
        ap.error("give --out and at least one url")
    out = allowed_out(a.out)
    if out is None:
        ap.error(f"--out {a.out} must sit inside the current directory or {tempfile.gettempdir()}; "
                 "for a scratchpad, cd into it and pass the page as an absolute path")
    waive = frozenset(x.strip() for x in a.waive.split(",") if x.strip())
    urls = [Path(u).resolve().as_uri() if Path(u).is_file() else u for u in a.urls]
    rows = measure(urls, [int(w) for w in a.widths.split(",")], out, a.wait, waive)
    print((out / "glance.toon").read_text(encoding="utf-8"), end="")
    return 1 if any(r["over"] != "-" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
