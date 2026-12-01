# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.62.0"]
# ///
"""See-first bench: how much a screen leans on reading.

For each URL and width it saves a normal and a text-redacted screenshot (every letter and digit a block), and counts what is read
instead of seen: visible words, words above the fold, explainer blocks (a non-control element
with 9 or more words of its own text) and the longest control label. The redacted shot goes to a
fresh critic for the glance test (references/see-first.md).

Run:
  uv run --script glance.py --out <dir> <url> [<url> ...] [--widths 390,1280] [--wait 1500]
  uv run --script glance.py --selftest
Writes <dir>/glance.toon and <dir>/<n>-<width>{,-blur}.png. Exit 1 when a view goes over budget.
"""
import argparse
import os
import sys
import tempfile
from pathlib import Path

BUDGET = {"explainers": 0, "fold_words": 40, "longest_label": 3}

MEASURE = """() => {
  const seen = (el) => {
    const s = getComputedStyle(el);
    if (s.visibility === "hidden" || s.display === "none" || Number(s.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };
  const words = (t) => (t.match(/[\\p{L}\\p{N}][\\p{L}\\p{N}'’.-]*/gu) || []).length;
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
    s = str(v)
    return '"' + s.replace('"', "'") + '"' if any(c in s for c in ',:"\n') or s != s.strip() else s


def to_toon(rows, budget):
    keys = ["view", "width", "words", "fold_words", "explainers", "longest_label", "over"]
    out = ["budget:"] + [f"  {k}: {v}" for k, v in budget.items()]
    out.append(f"views[{len(rows)}]{{{','.join(keys)}}}:")
    out += ["  " + ",".join(toon_value(r[k]) for k in keys) for r in rows]
    samples = [(r["view"], r["width"], s) for r in rows for s in r["explainer_samples"]]
    out.append(f"explainer_samples[{len(samples)}]{{view,width,text}}:")
    out += ["  " + ",".join(toon_value(x) for x in s) for s in samples]
    return "\n".join(out) + "\n"


def over(row, budget):
    return [k for k, limit in budget.items() if row[k] > limit]


def measure(urls, widths, out, wait):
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
                page.screenshot(path=str(out / f"{i}-{w}.png"), full_page=True)
                page.evaluate(REDACT)
                page.wait_for_timeout(100)
                page.screenshot(path=str(out / f"{i}-{w}-blur.png"), full_page=True)
                page.close()
                row = {"view": url, "width": w, **stats}
                row["over"] = "|".join(over(row, BUDGET)) or "-"
                rows.append(row)
        browser.close()
    (out / "glance.toon").write_text(to_toon(rows, BUDGET), encoding="utf-8")
    return rows


def inside_cwd(path):
    base = os.path.realpath(os.getcwd())
    full = os.path.realpath(path)
    if full != base and not full.startswith(base + os.sep):
        raise SystemExit(f"{path}: outside the current directory ({base}); run from a folder that contains it")
    return Path(full)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        wordy = d / "wordy.html"
        wordy.write_text("<h1>Printer</h1><p>Press the button below to start scanning your network for printers now.</p>"
                         "<button>Scan the whole network again now</button><p hidden>hidden words do not count here at all ok</p>")
        quiet = d / "quiet.html"
        quiet.write_text("<h1>Printer</h1><button aria-label='Scan the network'>⟳</button><span>78%</span>")
        rows = measure([wordy.as_uri(), quiet.as_uri()], [390], d / "out", 0)
        a, b = rows
        assert a["explainers"] == 1 and a["longest_label"] == 6 and a["over"] == "explainers|longest_label", a
        assert b["explainers"] == 0 and b["longest_label"] == 0 and b["over"] == "-", b
        assert a["words"] > b["words"]
        toon = (d / "out" / "glance.toon").read_text()
        assert "views[2]{view,width,words,fold_words,explainers,longest_label,over}:" in toon, toon
        assert (d / "out" / "1-390-blur.png").stat().st_size > 0
    print("selftest ok")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--widths", default="390,1280")
    ap.add_argument("--wait", type=int, default=1500)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return 0
    if not a.urls or not a.out:
        ap.error("give --out and at least one url")
    out = inside_cwd(a.out)
    rows = measure(a.urls, [int(w) for w in a.widths.split(",")], out, a.wait)
    print((out / "glance.toon").read_text(encoding="utf-8"), end="")
    return 1 if any(r["over"] != "-" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
