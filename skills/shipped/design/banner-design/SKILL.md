---
name: design-banner-design
description: Design a banner that puts the brand on one side and shows what the product does in four steps beside it, built in SVG or HTML at the exact platform size, exported to PNG and checked with the two-second, crop, contrast and grayscale tests. Use WHENEVER the user wants a banner, cover, header, social preview, README hero, ad or poster ("make a banner for this repo", "GitHub social preview", "X header", "LinkedIn cover", "YouTube channel art", "hero image", "ทำแบนเนอร์", "ปกโซเชียล", "แบนเนอร์โปรโมต"), wants a banner reviewed ("is this banner readable", "does it crop"), wants variants of one ("4 styles", "pixel / grid / riso / blueprint version", "let me review the options", "plan → artwork → reference → final"), or asks which size or style a placement needs. Not for full pages (design-core) or video.
---

# Banner

A banner gets two seconds. In that time it has to say whose it is and what the product does.
**Real banners set the composition.** Collect them before any copy or layout (step 2 below). The
house template, with the brand on one side and four steps beside it ending on the call to action,
is a fallback. Use it only when the references show that shape, never as the starting point. A
template with a new palette is the slop this skill exists to avoid.

Rules come from [references/principles.md](references/principles.md); the five layouts and where
each was seen from [references/layouts.md](references/layouts.md); sizes and the 22 art directions
from [references/sizes-and-styles.md](references/sizes-and-styles.md). The product's own
brand (logo, colors, fonts) always wins over both, the same order of authority as
[`../core/SKILL.md`](../core/SKILL.md).

## The fallback layout: brand side, four steps

Use it only when the references are laid out this way (workflow step 2).

```
┌──────────────┬───────────┬───────────┬───────────┬───────────┐
│ logo         │ 01        │ 02        │ 03        │ 04        │
│              │ Verb      │ Verb      │ Verb      │ Verb      │
│ NAME         │ one line  │ one line  │ one line  │ one line  │
│ one-line     │           │           │           │           │
│ promise      │ [proof:   │ [proof:   │ [proof:   │ [proof:   │
│              │  icons,   │  names,   │  numbers] │  ...]     │
│              │  names]   │           │           │           │
│              ├───────────┴───────────┴───────────┴───────────┤
│              │                       CTA: verb + command/URL │
└──────────────┴───────────────────────────────────────────────┘
  brand ~30%                 four steps ~70%
```

- **Brand side** (left in LTR, right in RTL): logo, name as the largest type on the canvas, one
  promise line and at most one line of facts. It is the core zone, so it has to survive every crop.
- **Four steps**, numbered 01-04, each a **verb** (Design, Build, Test, Ship) or the product's
  own four names when it has them (a person's four layers: Interface, Services, Data, Platform),
  one line of what it does, and the proof under it (the parts, a number, an icon). Four because a viewer holds about
  four things at once; fewer than three reads as a list, more than five as a menu.
  The steps are a sequence when the product is a pipeline, or four jobs when it is a toolkit:
  say which in the line under the name.
- **CTA** bottom-right, where the eye lands after step 04. One per banner, starts with a verb.
- The diagram above is `columns`. `rail`, `stairs`, `bento` and `stack` arrange the same parts
  differently; [layouts.md](references/layouts.md) says which fits which kind of four steps.
- Other ratios (square, story, leaderboard): [sizes-and-styles.md](references/sizes-and-styles.md#brand-side-layout-per-ratio).

## Workflow

1. **Brief.** Placement (it sets the exact size), audience, goal, the one idea. Gather the brand's logo,
   colors and fonts; if there are none, say so and use the core skill's defaults.
2. **References, always.** Collect 3-5 real banners for the same placement and the same kind of
   product: for a GitHub social preview, the `og:image` of respected repos and project sites in
   its category (read the `<meta property="og:image">` of the page and download the image), plus
   Dribbble or Behance shots searched by placement ("github social preview", "open graph image").
   Inspo and Awwwards hold websites, not banners: they can supply palette and type, never the
   composition. Save the banners as `refs/R01.png` and so on, then write `SHOTS.md` as described in
   [`reference-first.md`](../core/references/reference-first.md). For each reference, name its
   composition (one product shot, a terminal frame, type only, a diagram), its word count and
   what to take from it. If you find no banner, tell the user and ask for picks. Never fall back
   to the template without saying so.
3. **Copy, inside the references' word budget.** Name, promise line (6-12 words), CTA, and only as
   much proof as the references carry. Tool names, IDs and flags are on-demand detail
   ([see-first](../core/references/see-first.md)): they belong in the README, not on the banner.
   Ground every claim in the product.
4. **Composition and art direction.** Pick the composition from the references and cite the R
   numbers. Keep the brand's look if it has one, and leave the first default
   ([off-default.md](../core/references/off-default.md#visual-work-made-to-be-looked-at)). Show
   the product doing its job, such as its output, its screen or its result, rather than a list of
   what it does. The four-step template (`banner.py`) fits only when the references are laid out
   that way. Otherwise hand-write the SVG with the same `data-zone` / `data-bg` markers.
5. **Build** at the exact pixel size as SVG, text as live text, fonts subset and embedded. Write
   the banner as a spec (`<campaign>.banner.json`: size, brand, four steps, CTA, custom styles,
   variants) and render it with `uv run scripts/banner.py <spec>`. The spec is the file to save
   and share: anyone with the repo rebuilds every variant from it. Hand-written SVG works too. Critical content in the placement's safe zone (principles.md: central 80% under
   platform UI, otherwise 50px+ from every edge and outside the crop). Tag it `data-zone="core"`
   and each dark panel `data-bg` so the bench can measure it.
6. **Export** to PNG at 1× and 2×. Under the platform's limit (GitHub: 1 MB).
7. **Bench**: run every test in principles.md (two-second at ~400px, crop to the safe zone,
   contrast ≥ 4.5:1, grayscale, spelling). `uv run scripts/bench.py <banner.svg> [--margin 64]`
   exports the PNGs (1×, 2×, 400px, 1.91:1 crop) and measures safe zone, contrast, type size and
   file size; exit code = failures. It works on any SVG carrying the `data-zone` / `data-bg`
   markers. Grayscale and spelling stay eye checks on the exported PNGs.
   Then run the slop gate. bench.py measures the mechanics and misses slop. Give a fresh critic
   (a subagent with no brief, no history and no score) only the references and the 400px PNG, set
   side by side, with the prompt from [cook-loop.md §6](../core/references/cook-loop.md#6-critics).
   Below 8/10, or on any off-default tell (an edge stripe, rows of equal weight, mono lists of
   names, a word count above the references'), fix the three biggest gaps and run it again.
8. **Variants for review.** When the user wants options, keep the copy and vary three axes:
   colour style (the brand's palette on 3-4 grounds), making method (below) and layout (two per
   method, each placing the brand somewhere else). Build every method x layout x style, bench each,
   and launch the review board for the user. Don't hand over a list of file paths instead.
9. **Hand over** each variant: style name, preview, the bench results and the critic's score, the
   R numbers it took its composition from, file path and size.
   Name files `{campaign}/{style}-{w}x{h}.png`.

## The spec

```json
{
  "size": [1920, 1080],
  "brand": {"name": "…", "mark": "logo.svg", "promise": ["line", "line"], "facts": "…"},
  "steps": [{"num": "01", "verb": "…", "line": ["…", "…"], "items": [{"name": "…", "icon": "x.svg"}]}, …],
  "through": "what carries the request (stack only: a label along its line)",
  "cta": {"verb": "Hire", "detail": "url or command"},
  "styles": {"mine": {"bg": "#…", "panel": "#…", "on_panel": "#…", "fg": "#…", "fg2": "#…", "fg3": "#…",
                      "rule": "#…", "cta": "#…", "on_cta": "#…", "edge": null,
                      "pattern": "grid|dots", "pattern_color": "#…", "shadow": "#…", "accent": "#…"}},
  "variants": ["stack-mine", "columns-flat"]
}
```

Where a platform crops the image, `"content_ratio": [4, 3]` keeps all content inside the centred
4:3 area of the canvas (the brand panel colour still reaches the edge), and `bench.py --safe-ratio 4:3`
checks the crop and writes a `-safe.png` preview. A spec can list `"sizes": [[1200, 630], [1920, 1080]]` instead of one `size`; every variant renders at
each. `"fonts"` maps text roles to `family-weight` (`"title": "kanit-700"`); the Thai families are
Kanit, Anuphan and Mali, since Archivo and JetBrains Mono have no Thai. The `cover` layout takes a
`cover` block (kicker, title lines, note, author, motif) instead of `brand`, `steps` and `cta`, and the
`step` layout a `step` block (number, title, caption, a picture). A spec with `pages` renders several
images, each with its own layout and size; marketing's social-media blog-cover sub-skill documents both.
A game thumbnail is a `<game>.keyart.toon` brief rendered by the `keyart` layout (scene full-bleed, block
title, ribbon, callouts); [`../thumbnail-keyart/SKILL.md`](../thumbnail-keyart/SKILL.md) documents it.
`bench.py --bottom N` keeps text out of a band the platform covers, `--max-kb` sets the PNG limit.

Paths are relative to the spec. `mark`, `icon`, `facts`, `through`, `detail` and the last four style tokens are
optional; presets `flat`, `dark`, `minimal` need no `styles` entry. Layouts are drawn on a 1280-wide
grid and scaled, so any size from 2:1 to 16:9 renders. Text marked `data-zone="decor"` (a misregistered
duplicate, a watermark) is skipped by the bench.

## Variants and the review board

A variant changes how the picture is made and where things sit, never the copy. These are the
methods a designer reaches for, from [off-default.md](../core/references/off-default.md#visual-work-made-to-be-looked-at):

| Method | Made of | Fits |
|---|---|---|
| original | the composition as the references set it | the baseline every other row is judged against |
| pixel | everything but the type snapped to a cell grid (16 px at 1280), cells with a 1-2 px gap | screens, terminals, games, dev tools |
| Swiss grid | a visible column grid, crosshairs or rules through the focal point, thin strokes, square ends | tools, data, infrastructure |
| riso print | two inks out of register (offset 6-10 px), a halftone field, a slightly rough edge | launches, posters, anything that should feel made |
| blueprint | outlines only, a centre mark, one real dimension, a dot grid | hardware, APIs, protocols, anything engineered |

Draw the method into the geometry with a short generator, not as a filter over the finished image.
Type stays crisp in every method, so the bench still applies.

**Icons and floating chips.** Name what the product does with an icon plus one word, not a sentence
(Search, Read, Browse, Scan). Icons come from Font Awesome Free: fetch the SVG from
`https://unpkg.com/@fortawesome/fontawesome-free@<version>/svgs/solid/<name>.svg`, inline its path,
and credit "Font Awesome Free, CC BY 4.0" once in the brand README. Draw an icon Font Awesome
lacks with the `svg-icon-generator` skill, in the same stroke and grid. Never use emoji or unicode
pictographs. Set the words as floating chips around the picture: a pill with an icon and the
word, a hard offset shadow (no blur), a tilt of 2-3 degrees, a gap of at least 14 px between chips,
and the chips read clockwise in order. Place them by script, keeping them off the copy, the
brand, the picture's own content and the handle, and inside the safe zone. Chip text is core
text: 32 px at 1280 wide so it holds 10 px at phone width.

Give each method two layouts of its own, so no two rows share a composition. The brand's position
is what changes most: above the headline, inside the picture, top-right of a mirrored layout, a
footer under a rule, a corner tag, set vertically up the edge, under a right-aligned headline,
in a drawing's title block, or tied to the picture by a leader line. Fit the layout to the method:
a title block suits blueprint, a vertical edge suits Swiss grid, a cropped poster suits riso.

The review board shows each variant as a pipeline: **plan** (the wireframe: boxes for the brand,
the headline and the picture, labelled with what the method draws there), **artwork** (the
picture layer alone, without the type), **reference** (the R images that method draws on, with
the shot note), and **final** (the benched PNG, the phone-width copy and the bench lines). Write
`review.json` next to the images, then serve it:

```
bun scripts/review.ts <dir> [--no-open]                  # through Plannotator (default when installed)
bun scripts/review.ts <dir> --own [--port 4173] [--keep]   # the board's own server
bun scripts/review.ts <dir> --html                        # static <dir>/index.html
bun scripts/review.ts --selftest
```

When the user asks to review, launch the board yourself, run it in the background and wait.
The board is a wrapper over [Plannotator](https://github.com/backnotprop/plannotator): with
`plannotator` on the PATH it writes `<dir>/board.html` (static, all variants shown, no Pick or Send)
and runs `plannotator annotate board.html --gate --json`. Plannotator opens the browser. The
reviewer selects any banner or label and comments, then approves or sends feedback, and Plannotator
closes the session. Without Plannotator, or with `--own`, the board serves itself: Pick and a note
per variant, then **Send review**. After the send, the page shows "Review sent" and closes the tab.
If the server has stopped, the page keeps the picks and notes, and offers Try again and Copy review.

Either way the result goes to `<dir>/feedback.json` and one stdout line,
`REVIEW_FEEDBACK {...}`: `{"source": "plannotator", "decision": <Plannotator's JSON>}`, or
`{"picks": [...], "notes": {...}, "overall": "..."}` from the own server. Read it when the process
ends, then act on it: run critic rounds on the picks, or make the fixes the notes ask for. Never
restart or stop a board that is waiting for the user, because their send would fail.

The house theme for Plannotator is `assets/plannotator-th3.json` (ink and th3 yellow, both halves):
`plannotator theme add assets/plannotator-th3.json && plannotator theme use th3`.

```json
{"title": "…", "brief": "…", "groups": [{"id": "pixel", "name": "Pixel", "intent": "one line",
  "plan": "plan/pixel.svg", "refs": [{"src": "refs/R04.png", "note": "R04 what to take"}],
  "variants": [{"id": "pixel-night", "style": "night", "art": "art/pixel-night.svg",
                "final": "final/pixel-night-1280x640.png", "phone": "final/pixel-night-1280x640-400.png",
                "bench": ["worst contrast 15.86:1"], "pass": true}]}]}
```

A group is a method and its variants are the styles. The colour buttons switch every group at
once, and the overview grid at the top shows all finals side by side. Keep the board folder out
of git: it holds the references.

## Worked examples

- [examples/th3-skills](examples/th3-skills/README.md): this repo's GitHub social preview, the nine
  skills as four jobs, every layout in flat, dark and minimal (1280 × 640).
- [examples/th3r-fastwork](examples/th3r-fastwork/README.md): a freelancer's first Fastwork post
  (1920 × 1080, measured from Fastwork's 16:9 image boxes), the `stack` layout in two custom styles
  (blueprint, paper) and flat.

## Done when

- `refs/` + `SHOTS.md` hold 3-5 real banners, and the composition cites them.
- Every string is grounded and spelled right; one CTA; no more words than the references carry.
- A fresh critic scored it 8/10 or higher against the references.
- When variants were asked for: every method x style is benched and on the review board.
- The bench passes: nothing core outside the safe zone, every text color ≥ 4.5:1 (≥ 3:1 for
  large bold), the PNG under the platform limit, readable at phone width.
- The variant set exists if the placement needs it (primary, tight crop, text-light).
