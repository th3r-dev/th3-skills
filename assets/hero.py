# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.65.0", "brotli==1.2.1"]
# ///
"""Build the th3-skills README hero: hero.svg next to this file.

Left: every skill with the job it does (complete as a still, so reduced motion loses nothing).
Right: a stage that walks the skills one by one and shows each one's input and output,
while a highlight follows it down the index.

Run: uv run assets/hero.py   (uv installs fonttools + brotli from the header)
Helpers and fonts come from skills/shipped/design/core/assets/hero.py.
"""
import importlib.util, os
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "dc_hero", os.path.join(HERE, "..", "skills", "shipped", "design", "core", "assets", "hero.py"))
dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dc)
Doc, embed_fonts, width, Y, INK, INK2, INK3 = dc.Doc, dc.embed_fonts, dc.width, dc.Y, dc.INK, dc.INK2, dc.INK3
import sys  # noqa: E402
sys.path.insert(0, HERE)
from icons import icon  # noqa: E402

W, H = 1280, 720
SLIDE = 2.8

SKILLS = [
    ("th3-skills", "the front door, routes the task",
     ["any job for this toolkit"], ["the skill that owns it,", "plans by default to build"]),
    ("plans", "idea to a tested PR",
     ["“prove this works”"], ["agent-kit, design, software-engineer,", "a PR built to a councilled spec"]),
    ("design", "screens, flows, banners, scored",
     ["a live page, a brief,", "an author's own 9.8"], ["a Figma screen and its flow,", "a banner; critic-scored 9.4"]),
    ("marketing", "prices, listings and posts",
     ["a salary, monthly costs,", "a marketplace category"], ["4 packages, none at a loss,", "a listing, a post to sell it"]),
    ("agent-kit", "cheaper agent runs",
     ["every agent on the top tier,", "briefs that differ"], ["the cheapest tier that works,", "one cached prefix"]),
    ("cross-agent-skills", "skills any agent can run",
     ["a skill written for Claude,", "a Codex session"], ["a skill any agent runs,", "handoffs by label and PR"]),
    ("thai-mock-naming", "mock names that are fake on sight",
     ["a test user who looks", "like a real person"], ["a marker name: fake on sight,", "one grep finds every row"]),
    ("software-engineer", "devops, qa, containers, release",
     ["a server change, a CVE,", "a Dockerfile, a release"], ["a change report, a scan,", "QA evidence, a release PDF"]),
    ("security-team", "blue team for your own systems",
     ["“security pass on our staging”", "a signed scope"], ["fix tickets, qa retests,", "a test and an alert per finding"]),
    ("documentation", "docs in one house style",
     ["a Markdown file, notes,", "a timesheet"], ["a vN.n PDF in the house", "theme: docs, minutes, man-days"]),
    ("game-dev", "idea to playable game",
     ["“an obby where the floor", "follows the music”"], ["a brief, a Roblox place,", "a playtest the agent ran"]),
]
CYCLE = round(SLIDE * len(SKILLS), 3)


def build():
    d = Doc(CYCLE)
    out = []
    L = 64

    out.extend([
        d.t(L, 112, "th3-skills", 72, INK, 800, maxw=560),
        d.t(L, 156, "Claude Code skills. Each one does a whole job.", 22, INK2, 500, maxw=560),
    ])

    NX, JX, RIGHT = L + 20, L + 270, 628
    row = lambda i: 216 + i * 38
    for i, (name, job, _, _) in enumerate(SKILLS):
        y = row(i)
        out.extend([
            f'<rect x="{L}" y="{y - 11}" width="8" height="8" fill="{INK}"/>',
            d.t(NX, y, name, 15, INK, 800, mono=True, maxw=JX - NX - 14),
            d.t(JX, y, job, 16, INK2, 500, maxw=RIGHT - JX),
        ])
        hl = d.window(i * SLIDE, (i + 1) * SLIDE, base=1 if i == 0 else 0, rise=0)
        out.append(f'<g class="{hl}"><rect x="{L - 10}" y="{y - 25}" width="{RIGHT - L + 20}" height="36" fill="{INK}"/>'
                   + d.t(NX, y, name, 15, Y, 800, mono=True) + d.t(JX, y, job, 16, Y, 500) + "</g>")

    out.append(d.t(L, 698, "/plugin install th3-skills --marketplace th3r-dev/th3-skills", 14, INK3, 500, mono=True,
                   maxw=RIGHT - L))

    X0, X1 = 700, 1216
    SW = X1 - X0
    top = row(0) - 25
    out.append(f'<rect x="{X0}" y="{top}" width="{SW}" height="{row(len(SKILLS)) + 11 - top}" fill="none" stroke="{INK}" stroke-width="2"/>')
    PX = X0 + 28
    for i, (name, job, src, res) in enumerate(SKILLS):
        t0 = i * SLIDE
        base = 1 if i == 0 else 0
        part = lambda dt: d.window(t0 + dt, t0 + SLIDE, base=base)
        g = []
        tw = SW - 56 - 84
        tz = next(z for z in (30, 26, 22) if width(name, z, "arc-800") <= tw)
        g.append(f'<g class="{part(0)}">' + d.t(PX, top + 64, name, tz, INK, 800, maxw=tw)
                 + icon(name, X1 - 28 - 68, top + 18, 68) + "</g>")
        iy = top + 104
        box = f'<rect x="{PX}" y="{iy}" width="{SW - 56}" height="96" fill="none" stroke="{INK}" stroke-width="1.5"/>'
        txt = d.t(PX + 16, iy + 26, "in", 13, INK3, 500, mono=True)
        txt += "".join(d.t(PX + 16, iy + 56 + k * 24, s, 17, INK, 800, mono=True, maxw=SW - 88) for k, s in enumerate(src))
        g.append(f'<g class="{part(0.1)}">{box}{txt}</g>')
        ax, ay1, ay2 = X0 + SW / 2, iy + 110, iy + 150
        g.append(f'<g class="{part(0.5)}"><path d="M{ax} {ay1}V{ay2 - 2}M{ax - 7} {ay2 - 9}L{ax} {ay2}L{ax + 7} {ay2 - 9}" '
                 f'stroke="{INK}" stroke-width="2.5" fill="none"/></g>')
        oy = iy + 164
        box = f'<rect x="{PX}" y="{oy}" width="{SW - 56}" height="96" fill="{INK}"/>'
        txt = d.t(PX + 16, oy + 26, "out", 13, Y, 500, mono=True)
        txt += "".join(d.t(PX + 16, oy + 56 + k * 24, s, 17, Y, 800, mono=True, maxw=SW - 88) for k, s in enumerate(res))
        g.append(f'<g class="{part(0.8)}">{box}{txt}</g>')
        out.extend(g)

    py = row(len(SKILLS)) + 11 - 24
    tw = (SW - 56 - len(SKILLS) * 6) / (len(SKILLS) + 1)
    for i in range(len(SKILLS)):
        x = PX + i * (tw + 6)
        out.append(f'<rect x="{x:.1f}" y="{py}" width="{tw:.1f}" height="4" fill="{INK}" opacity=".2"/>')
        on = d.window(i * SLIDE, (i + 1) * SLIDE, base=1 if i == 0 else 0, rise=0)
        out.append(f'<rect class="{on}" x="{x:.1f}" y="{py}" width="{tw:.1f}" height="4" fill="{INK}"/>')

    label = ("th3-skills: Claude Code skills, each doing a whole job. "
             + " ".join(f"{n}: {j}. In: {' '.join(s)}. Out: {' '.join(r)}." for n, j, s, r in SKILLS))
    css = (embed_fonts(d.text)
           + ".a{font-family:A,'Helvetica Neue',Arial,sans-serif}"
           + ".m{font-family:M,ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre}"
           + "".join(d.css)
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
            f'<style>{css}</style><rect width="{W}" height="{H}" fill="{Y}"/>{"".join(out)}</svg>')


if __name__ == "__main__":
    svg = build()
    path = os.path.join(HERE, "hero.svg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"{path}: {len(svg) / 1024:.0f} KB, {CYCLE:.1f} s loop")
