# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.65.0", "brotli==1.2.1"]
# ///
"""Build one animated hero per skill: skills/<name>/assets/hero.svg.

Left: the skill's name, its claim, and how to install it. Right: the steps it really runs (from its
SKILL.md); a marker walks down them, each step inverts while it runs and keeps a tick when done,
then the output appears. The still (reduced motion) shows every step ticked and the output.
design's core sub-skill also has its own hero (skills/shipped/design/core/assets/hero.py).

Run: uv run assets/skill_heroes.py [name ...]   (uv installs fonttools + brotli from the header)
"""
import glob, importlib.util, os, sys
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_spec = importlib.util.spec_from_file_location(
    "dc_hero", os.path.join(ROOT, "skills", "shipped", "design", "core", "assets", "hero.py"))
dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dc)
Doc, embed_fonts, width, Y, INK, INK2, INK3 = dc.Doc, dc.embed_fonts, dc.width, dc.Y, dc.INK, dc.INK2, dc.INK3
sys.path.insert(0, HERE)
from icons import icon  # noqa: E402

W, H = 1280, 640
INSTALL = {g: "software-engineer" for g in ("devops", "qa", "containers", "dependency-vuln-explainer")}

SKILLS = {
    "th3-skills": (
        ["The front door to", "the whole toolkit."],
        ["One command routes your task", "to the skill that owns it."],
        [("Read", "what the task actually is"), ("Route", "plans, design, software-engineer…"),
         ("Default", "plans runs the build pipeline"), ("Hand off", "the right skill takes it")],
        ["the right skill, picked for you,", "plans by default to build"]),
    "plans": (
        ["One idea in,", "a tested PR out."],
        ["Routes agent-kit, design and", "software-engineer through a spec."],
        [("Team", "agent-kit sets up routing and board"), ("Clean", "design plus a councilled SRS"),
         ("Build", "qa and devops, cheap and self-checked"), ("Ship", "ticket, report, PR into dev")],
        ["a tested PR, built to a spec", "a council pressure-tested"]),
    "cross-agent-skills": (
        ["Skills any agent can run,", "not just Claude."],
        ["Codex, Cursor, Gemini or an MCP client,", "with reliable handoffs between them."],
        [("Read", "what a non-Claude agent skips"), ("Fix", "the tool a skill assumes"),
         ("Hand off", "a label and a PR, not chat"), ("Check", "the other agent can run it")],
        ["a skill that works on any agent,", "and a clean handoff protocol"]),
    "design": (
        ["Design from references,", "scored by a critic."],
        ["Four sub-skills: core, flow,", "banner-design, thumbnail-keyart."],
        [("core", "principles, taste, a scored loop"), ("flow", "Figma screens with their flow"),
         ("banner-design", "brand side, four jobs, a CTA"), ("thumbnail-keyart", "a game in one frame, read back blind")],
        ["a design that passes the critic", "and the bench, not the author"]),
    "marketing": (
        ["Price from your costs,", "sell in the form's fields."],
        ["Five sub-skills: strategy, pricing,", "listing, social-media, onboarding."],
        [("Market", "measure the category first"), ("Costs", "your numbers, averages for gaps"),
         ("Price", "no package below break-even"), ("Listing", "field by field, checked"),
         ("Images", "service, steps, work sample"),
         ("Post", "a blog post and cover, benched"), ("Onboard", "first run to the aha moment")],
        ["a listing that pastes clean", "and packages that never lose money"]),
    "security-team": (
        ["Attack your own system,", "then guard it."],
        ["Blue team: runs only when you call it,", "fixes through software-engineer and qa."],
        [("Scope", "the owner signs off, staging first"), ("Assess", "harness, ARTEX, a coverage ledger"),
         ("Confirm", "reproduced twice, a negative control"), ("Fix", "a ticket for software-engineer"),
         ("Retest", "qa posts the evidence"), ("Guard", "a regression test, a detection rule")],
        ["every finding fixed, retested", "and caught next time"]),
    "agent-kit": (
        ["Cheaper agent runs,", "same prefix every time."],
        ["The right tier, a finish line,", "one cached prefix for every brief."],
        [("Inline?", "a few tool calls: no agent"), ("Tier", "haiku, sonnet, or inherit"),
         ("Build", "a fingerprinted outline, locally"), ("Brief", "outline first, task and check last"),
         ("Stats", "hit rate per agent, cold ones named")],
        ["one total hit rate,", "and which agents missed"]),
    "thai-mock-naming": (
        ["Thai mock names,", "fake on sight."],
        ["Real Thai text for the code to handle,", "and one grep finds every row."],
        [("Generate", "marker names from approved tokens"), ("Seed", "fixtures, samples, demo users"),
         ("Lint", "real-looking names flagged on edit"), ("Find", "grep the marker, clean up")],
        ["no test row mistaken", "for a real person"]),
    "dependency-vuln-explainer": (
        ["Does this CVE", "actually reach you?"],
        ["How the attack works, and whether", "your code ever calls it."],
        [("Intake", "alert, GHSA, CVE or audit finding"), ("Locate", "the lockfile path that pulls it in"),
         ("Reach", "does your code call the sink?"), ("Fix", "options ranked by effort and risk"),
         ("Explain", "attack and path as diagrams"), ("Card", "a vuln card agents can act on")],
        ["CVSS 10.0, real priority low:", "not reachable from your app"]),
    "devops": (
        ["Infra changes,", "in a fixed order."],
        ["change, server-setup, release-scope,", "network and system diagrams."],
        [("Harden", "a fresh server, audited"), ("Investigate", "read-only first"),
         ("Plan", "steps and rollback, approved"), ("Change", "one step at a time"),
         ("Verify", "the same command as before"), ("Report", "before, steps, after, rollback")],
        ["a change record with", "its SEV level and timeline"]),
    "software-engineer": (
        ["Build, test, ship", "and run it."],
        ["Five groups: devops, qa, containers,", "dependency-vuln-explainer, release-docs."],
        [("devops", "infra change, report, rollback"), ("qa", "evidence that holds up in review"),
         ("containers", "tools, small image, security audit"), ("vuln", "does this CVE reach you?"),
         ("release-docs", "one PDF for PM, BA and QA")],
        ["a change, a test run, an image,", "a release: each one proven"]),
    "qa": (
        ["QA evidence that", "holds up in review."],
        ["Five sub-skills for web portals,", "one team format."],
        [("test-design", "business first, gaps found"), ("answer-review", "four lenses, one remark per row"), ("evidence", "every claim shown, read back"),
         ("excel-import", "validate, submit, check the DB"), ("ticket-report", "the result on the Jira ticket")],
        ["an evidence .xlsx and", "a report on the ticket"]),
    "documentation": (
        ["Any work product,", "documented one way."],
        ["Skeletons, minutes, man-days,", "a versioned PDF, then merge or stamp."],
        [("Gather", "the facts from the work"), ("Ground", "checked against the source"),
         ("Summarize", "into the right skeleton"), ("Build", "Markdown to a vN.n PDF"),
         ("Merge", "annexes and stamps via pdf-lib")],
        ["a versioned PDF,", "changes highlighted"]),
    "game-dev": (
        ["Idea to playable game,", "motivation first."],
        ["Design, Roblox, VFX, UI, models,", "and MCP for every engine."],
        [("Motivation", "who plays and which drive"), ("Brief", "one page, the loop first"),
         ("Engine", "web, or Roblox Studio"), ("Build", "the core loop, run and looked at"),
         ("UI", "a brief, then a playtest per device"), ("Grow", "one feature a sitting")],
        ["a game you can play,", "and the next feature named"]),
    "containers": (
        ["Containers, set up,", "small and audited."],
        ["Five sub-skills: setup, images,", "security-audit, server, podman."],
        [("setup", "doctor.py: what is installed"), ("images", "multi-stage, pinned, non-root"),
         ("audit", "build file, CVEs, secrets"), ("server", "quadlet or compose, linted"),
         ("podman", "the disk space back")],
        ["an audited image, running", "as a stack that survives a reboot"]),
}


def fit(s, maxw, key, sizes=(72, 64, 56, 50, 44, 40, 36, 32)):
    for z in sizes:
        if width(s, z, key) <= maxw:
            return z
    raise ValueError(f"{s!r} does not fit {maxw}px")


def build(name):
    claim, sub, steps, result = SKILLS[name]
    out = []
    n = len(steps)
    ENTER, LEAD, STEP, HOLD, MOVE = 2.0, 0.4, 1.2, 2.8, 0.25
    cycle = LEAD + n * STEP + HOLD
    end = cycle - 0.4
    d = Doc(cycle, delay=ENTER)

    L, COL = 64, 520
    nz = fit(name, COL, "arc-800")
    out.extend([
        icon(name, L, 44, 96, cls=d.enter(0.0)),
        d.t(L, 214, name, nz, INK, 800, cls=d.enter(0.1), maxw=COL),
    ])
    for i, s in enumerate(claim):
        out.append(d.t(L, 278 + i * 40, s, 32, INK, 800, cls=d.enter(0.3 + i * 0.1), maxw=COL))
    for i, s in enumerate(sub):
        out.append(d.t(L, 378 + i * 30, s, 21, INK2, 500, cls=d.enter(0.6 + i * 0.1), maxw=COL))
    out.append(d.t(L, 600, f"npx skills@latest add th3r-dev/th3-skills --skill {INSTALL.get(name, name)}", 14, INK3, 500,
                   mono=True, maxw=W - 2 * L))

    X0, X1 = 660, 1216
    RX, RW, RH, GAP = X0 + 40, X1 - X0 - 40, 46, 12
    block = n * (RH + GAP) + 10 + 96
    top = round((560 - block) / 2) + 16
    ry = lambda i: top + i * (RH + GAP)
    rail = X0 + 12
    oy = ry(n) + 10

    out.append(f'<path d="M{rail} {ry(0) + RH / 2}V{oy + 48}" stroke="{INK}" stroke-width="2" opacity=".25"/>')
    for i, (step, detail) in enumerate(steps):
        y = ry(i)
        t = LEAD + i * STEP
        cy = y + RH / 2
        row = (f'<rect x="{RX}" y="{y}" width="{RW}" height="{RH}" fill="none" stroke="{INK}" stroke-width="1.5"/>'
               + d.t(RX + 16, cy + 6, step, 16, INK, 800, mono=True)
               + d.t(RX + 182, cy + 6, detail, 16, INK2, 500, maxw=RW - 182 - 44))
        out.append(f'<g class="{d.enter(0.9 + i * 0.08)}">{row}</g>')
        run = d.window(t, t + STEP, base=0, rise=0, fin=0.12, fout=MOVE)
        out.append(f'<g class="{run}"><rect x="{RX}" y="{y}" width="{RW}" height="{RH}" fill="{INK}"/>'
                   + d.t(RX + 16, cy + 6, step, 16, Y, 800, mono=True)
                   + d.t(RX + 182, cy + 6, detail, 16, Y, 500) + "</g>")
        tick = d.show(t + STEP - MOVE, end, rise=0, fin=0.2)
        out.extend([
            f'<path class="{tick}" d="M{RX + RW - 30} {cy}l6 6l11-12" stroke="{INK}" stroke-width="3" fill="none"/>',
            f'<circle cx="{rail}" cy="{cy}" r="5" fill="{Y}" stroke="{INK}" stroke-width="2"/>',
        ])

    oc = d.show(LEAD + n * STEP, end)
    out.append(f'<g class="{oc}"><rect x="{RX}" y="{oy}" width="{RW}" height="96" fill="{INK}"/>'
               + d.t(RX + 16, oy + 26, "out", 13, Y, 500, mono=True)
               + "".join(d.t(RX + 16, oy + 56 + k * 24, s, 17, Y, 800, mono=True, maxw=RW - 32)
                         for k, s in enumerate(result)) + "</g>")

    stops = [ry(i) + RH / 2 for i in range(n)] + [oy + 48]
    final = stops[-1]
    p = d.p
    kf = f"0%{{transform:translateY({stops[0] - final:.0f}px);opacity:0}}"
    kf += f"{p(LEAD)}%{{transform:translateY({stops[0] - final:.0f}px);opacity:1}}"
    for i in range(1, n + 1):
        t = LEAD + i * STEP
        kf += f"{p(t - MOVE)}%{{transform:translateY({stops[i - 1] - final:.0f}px);opacity:1}}"
        kf += f"{p(t)}%{{transform:translateY({stops[i] - final:.0f}px);opacity:1}}"
    kf += f"{p(end)}%{{transform:none;opacity:1}}100%{{transform:none;opacity:0}}"
    walk = d.loop("walk", kf)
    out.append(f'<circle class="{walk}" cx="{rail}" cy="{final}" r="9" fill="{INK}"/>')

    label = (f"{name}: {' '.join(claim)} {' '.join(sub)} Steps: "
             + "; ".join(f"{s}, {dt}" for s, dt in steps) + f". Output: {' '.join(result)}.")
    css = (embed_fonts(d.text)
           + ".a{font-family:A,'Helvetica Neue',Arial,sans-serif}"
           + ".m{font-family:M,ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre}"
           + "".join(d.css)
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
           f'<style>{css}</style><rect width="{W}" height="{H}" fill="{Y}"/>{"".join(out)}</svg>')
    return svg, cycle


if __name__ == "__main__":
    for name in sys.argv[1:] or SKILLS:
        svg, cycle = build(name)
        d = os.path.join(glob.glob(os.path.join(ROOT, "skills", "*", INSTALL.get(name, ""), name))[0], "assets")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "hero.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(f"{name}: {len(svg) / 1024:.0f} KB, {cycle:.1f} s loop")
