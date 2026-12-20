# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.62.0", "pillow==12.3.0"]
# ///
"""Film how a page moves: one strip per phase, and how long and how much it moved.

  uv run --script motion.py --out <dir outside the repo> <url or page.html> [...]
  uv run --script motion.py --check --out <dir> <url> [...]     # own pages: also follow a link, test reduced motion
  uv run --script motion.py --selftest

Phases: load, hover (the three largest linked pictures or cards), scroll; with --check also go (press the first of
them) and reduced (load again under prefers-reduced-motion). Without --check nothing is pressed, so it is safe on
other people's sites. Each phase gives <n>-<phase>.png, eight frames in time order with their ms.

Findings with --check, exit 1 on any:
  still-load    nothing moves as the page opens
  still-hover   no picture or card answers the pointer
  hard-cut      pressing a card swaps the page in a single frame
  no-rest       the page still moves for over 0.6 s on load under prefers-reduced-motion
"""
import argparse
import base64
import io
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PHASES = ("load", "hover", "scroll", "go", "reduced")
SIZE = {"width": 1440, "height": 900}
CHANGED, REST_MS, CALM_MS, TILE = 0.002, 260, 600, 360
TARGETS = """() => [...document.querySelectorAll("a, button, [role=button]")].map(e => {
  const r = e.getBoundingClientRect();
  return {x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, Math.max(innerHeight - r.top - 20, 1)),
          area: r.width * r.height, seen: r.top < innerHeight - 40 && r.bottom > 90 && r.left < innerWidth && r.right > 0,
          art: !!e.querySelector("img, svg, picture, canvas, video") || r.height > 120};
}).filter(t => t.seen && t.area > 900 && t.area < innerWidth * innerHeight * .8 && t.y < innerHeight && t.x > 0 && t.x < innerWidth)
  .sort((a, b) => b.art - a.art || b.area - a.area).slice(0, 3)"""


class Film:
    def __init__(self, page):
        self.frames, self.cdp = [], page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self.keep)
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 60, "maxWidth": 720, "maxHeight": 450})

    def keep(self, event):
        self.frames.append((event["metadata"]["timestamp"], base64.b64decode(event["data"])))
        self.cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

    def stop(self):
        self.cdp.remove_listener("Page.screencastFrame", self.keep)
        self.cdp.send("Page.stopScreencast")

    def cut(self):
        taken, self.frames = self.frames, self.frames[-1:]
        return taken


def share(one, two):
    from PIL import ImageChops
    size = (180, 112)
    grey = ImageChops.difference(one.resize(size), two.resize(size)).convert("L").histogram()
    return sum(grey[24:]) / (size[0] * size[1])


def measure(frames):
    from PIL import Image
    shots = [(stamp, Image.open(io.BytesIO(data)).convert("RGB")) for stamp, data in frames]
    if not shots:
        return [], 0, 0.0, 0
    start, moving, most, steps = shots[0][0], 0, 0.0, 0
    before, one = shots[0]
    for after, two in shots[1:]:
        changed = share(one, two)
        if changed < CHANGED:
            continue
        gap = (after - before) * 1000
        most, steps = max(most, changed), steps + 1
        moving += gap if gap <= REST_MS else 0
        before, one = after, two
    return [((stamp - start) * 1000, shot) for stamp, shot in shots], round(moving), most, steps


def strip(shots, out):
    from PIL import Image, ImageDraw
    if not shots:
        return
    end = shots[-1][0]
    picks = [min(shots, key=lambda s, at=end * i / 7: abs(s[0] - at)) for i in range(8)]
    tall = round(TILE * SIZE["height"] / SIZE["width"])
    sheet = Image.new("RGB", (TILE * 4, (tall + 18) * 2), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (stamp, shot) in enumerate(picks):
        x, y = i % 4 * TILE, i // 4 * (tall + 18)
        sheet.paste(shot.resize((TILE - 4, tall)), (x, y + 18))
        draw.text((x + 4, y + 3), f"{stamp:.0f} ms", fill="black")
    sheet.save(out)


def open_page(page, url):
    page.goto("about:blank")
    page.goto(url, wait_until="domcontentloaded", timeout=30000)


def film_page(browser, url, check):
    page = browser.new_page(viewport=SIZE)
    film, cuts = Film(page), {}
    open_page(page, url)
    page.wait_for_timeout(3500)
    cuts["load"] = film.cut()
    targets = page.evaluate(TARGETS)
    for target in targets:
        page.mouse.move(target["x"], target["y"], steps=4)
        page.wait_for_timeout(700)
    cuts["hover"] = film.cut()
    if check and targets:
        page.mouse.click(targets[0]["x"], targets[0]["y"])
        page.wait_for_timeout(1500)
        cuts["go"] = film.cut()
        open_page(page, url)
        page.wait_for_timeout(1500)
        film.cut()
    for _ in range(10):
        page.mouse.wheel(0, 260)
        page.wait_for_timeout(180)
    page.wait_for_timeout(500)
    cuts["scroll"] = film.cut()
    film.stop()
    page.close()
    if check:
        page = browser.new_page(viewport=SIZE, reduced_motion="reduce")
        film = Film(page)
        open_page(page, url)
        page.wait_for_timeout(2000)
        cuts["reduced"] = film.cut()
        film.stop()
        page.close()
    return cuts


def findings(rows):
    if rows["load"][0] < 120:
        yield "still-load"
    if rows.get("hover", (0, 0, 0))[0] < 60:
        yield "still-hover"
    if "go" in rows and rows["go"][2] <= 1:
        yield "hard-cut"
    if "reduced" in rows and rows["reduced"][0] > CALM_MS:
        yield "no-rest"


def run(urls, out, check):
    from playwright.sync_api import Error, sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n, url in enumerate(urls, 1):
            try:
                cuts = film_page(browser, url, check)
            except Error as problem:
                print(f"{n} {url}: {str(problem).splitlines()[0]}")
                bad += 1
                continue
            rows = {}
            print(f"{n} {url}")
            for phase in (x for x in PHASES if x in cuts):
                shots, moving, most, steps = measure(cuts[phase])
                strip(shots, out / f"{n}-{phase}.png")
                rows[phase] = (moving, most, steps)
                print(f"  {phase:<8}{moving:>5} ms moving, {steps:>3} steps, up to {most:.0%} of the screen")
            found = list(findings(rows)) if check else []
            bad += len(found)
            for name in found:
                print(f"  {name}")
        browser.close()
    return 1 if bad else 0


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        return None


def selftest():
    still = "<body style='background:#fff'><a href='b.html'><div style='width:400px;height:300px;background:#25f'></div></a>"
    rise = ("<style>@keyframes r{from{transform:translateX(700px)}}a{display:block;width:400px;height:300px;background:#25f;"
            "animation:r .9s .3s backwards;transition:transform .3s}a:hover{transform:translateY(90px)}"
            "@view-transition{navigation:auto}::view-transition-old(root),::view-transition-new(root){animation-duration:.5s}"
            "@media(prefers-reduced-motion:reduce){a{animation:none}}</style><a href='c.html'><svg></svg></a>")
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name, text in (("a.html", still), ("b.html", "<body style='background:#000'>"), ("d.html", rise), ("c.html", rise.replace("<a ", "<body style='background:#f40'><a "))):
            (tmp / name).write_text("<!doctype html>" + text, encoding="utf-8")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(tmp)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            got = {}
            for name in ("a", "d"):
                cuts = film_page(browser, f"http://127.0.0.1:{server.server_port}/{name}.html", True)
                rows = {k: measure(v)[1:] for k, v in cuts.items()}
                got[name] = (set(findings(rows)), rows)
            browser.close()
        server.shutdown()
    assert {"still-load", "still-hover", "hard-cut"} <= got["a"][0], got["a"]
    assert not got["d"][0], got["d"]
    print("selftest ok")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("urls", nargs="*")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.urls or not args.out:
        parser.error("give --out <dir> and at least one page, or --selftest")
    return run([u if "://" in u else Path(u).resolve().as_uri() for u in args.urls], args.out, args.check)


if __name__ == "__main__":
    sys.exit(main())
