---
name: design-core
description: >-
  Shared design principles that the other design skills build on. Covers visual composition (alignment, contrast, hierarchy, proximity, white space, repetition, unity), actions (which form a button, link, switch or menu takes), page structure (header, hero, type, responsive widths, motion), interface writing (voice, tone, labels, errors, empty states, field hints), and an interface quality baseline (states, accessibility, focus, motion, copy, AI tells). Use when designing or reviewing a screen, page, component, flow, or UI copy, when another design skill (design-flow, figma-generate-design, a frontend build) is about to place or write something, or when the user asks "review this design", "is this layout right", "check the UI copy", "design principles", "หลักการออกแบบ", "ตรวจงานดีไซน์", "เขียนข้อความบนหน้าจอ", or says a screen or page "looks generic", "looks AI-made", "needs more taste", "every button looks the same", "square buttons", "make it responsive", "fix the hero", "pick a theme", "colour scheme", "which font", "design system", "ugly button", "ugly navbar", "fix the header", "add motion", "too much text", "too wordy", "explains too much" or "should be obvious without reading" (see first, understand first: the glance test and word budget), or an open creative choice (a name, headline, palette, poster, cover, game idea) is left to the agent or called "too generic", "boring", "typical AI", "too safe", "cliché" or "seen it before", or wants to design from reference images, Inspo or Awwwards references, three variants, or a long "cook" iteration loop scored against references, or hands over one picture of a robotic animal, machine or device to rebuild in three.js as an object that takes itself apart (a "cutaway", "exploded view", "make this image a 3D model that comes apart", a 60 fps teardown film with a synced score). Not a style of its own: it never overrides the file's or product's existing design system.
---

# Design Core

The principles every design skill in this repo applies, in one place, so each skill doesn't
restate them. Other skills load this one; this one doesn't do Figma calls, captures or code.

## Order of authority

1. **The user's explicit request.**
2. **The product's own system**: its components, variables, text styles, term list and
   capitalization. A file that uses Title Case on buttons keeps Title Case.
3. **Platform rules** for where the design ships (Apple HIG, Material, WCAG).
4. **This skill's defaults.** They fill gaps; they never replace something that already exists.

When two rules here disagree with the product, report the gap. Don't silently restyle.

## The rules in short

**See first** (detail and checks: [references/see-first.md](references/see-first.md)). This leads;
everything below serves it.

- A glance answers three questions before any reading: what is this, what state is it in, what do
  I press next. The object and its state are drawn; the next action is the most visible pressable
  thing.
- Labels are 1–3 words. A sentence needs a reason only a sentence carries (an error's fix, a
  destructive confirmation). Help, paths and settings summaries live one step away.
- Feedback happens on the thing touched. A fact appears once per view.
- Fewer visible words, never fewer accessible names.
- Icons from Font Awesome Free only (inline SVG when bundled, credited once); generated web assets
  from web-asset-generator; never emoji or unicode pictographs as icons.
- Draw the object schematically on a quiet base; only abnormal state is saturated, encoded by colour
  plus shape plus one word.
- Checked by [`scripts/glance.py`](scripts/glance.py) (word budget, text-blurred shots, and
  findings by id: gradient-bg, glass, glow, purple-accent, emoji, stock-copy, radius-scale,
  unlabeled, contrast, tap-size, focus, overflow, boxed-nav, box-crowd, instant-press, empty-side, nav-texture, odd-corner) and a fresh critic who sees only the blurred shots.

**Composition** (detail and checks: [references/visual-principles.md](references/visual-principles.md))

- One focal point per screen. Hierarchy decides what is seen first, second, third.
- Every element sits on a grid line, a shared edge, or a baseline. Use auto layout, not nudging.
- Related things sit close; unrelated groups get more space between them than within them.
- Spacing, color, type and radius come from tokens. Repetition of the same values is what makes
  a screen feel designed.
- Contrast is for meaning: the primary action, the error, the current item. Not decoration.

**Design system first** (detail and checks: [references/design-system.md](references/design-system.md))

- Open style choices become three working directions on one board, two for a
  [small tool](references/design-system.md#a-small-tool-takes-the-short-way); the user picks direction, colours and pictures before
  any screen is built. The pick is frozen in `design/system.toon`, where each token and component cites a reference.
- The theme lives in the pictures and the words. Header, buttons and fields stay plain.
- Parts come from the product, then a maintained library, then by hand ([product-design.md](references/product-design.md#5-look-and-parts)).
  A whole product also needs decisions, a flow, a brand and a cover before its screens.

**Actions** (detail and checks: [references/actions.md](references/actions.md))

- The form follows the job: the one next step is filled, going somewhere is a link or the whole row, a state is a
  segmented control that saves itself, search is one field, the rest sits in a menu or a toolbar.
- The same rectangle with an icon and a word for everything is the default here. The shape comes from the approved system,
  never from the theme.

**Page structure** (detail and checks: [references/page-structure.md](references/page-structure.md))

- Header, first screen, type, widths and motion are five decisions in the plan, not what is left after the art.
- The first screen is one composition that uses the width. Each width is composed, 820 included.
- A showcase page has one motion moment taken from its subject.

**Writing** (detail and checks: [references/writing.md](references/writing.md)), for the words
that survive see-first:

- Most important information first. One idea per screen when you can.
- Buttons and links start with a verb and say what happens: "Send", "Save draft", not "OK",
  "Let's go", or "Click here".
- Errors sit next to the problem, don't blame, and say how to fix it.
- Empty states show the empty object and the one button that fills it; no paragraph.
- Keep one term per concept, one capitalization style per element type, no "we".

**Interface baseline** (detail and checks: [references/interface-quality.md](references/interface-quality.md))

- Every screen has its default, empty, loading and error state, and long content doesn't break it.
- Every control is reachable and named: label, focus ring, contrast, target size.
- Motion answers a press, shows where something went, or says once what the product is. It respects reduced motion.
- No AI tells: decorative gradients, a generic three-card row, rounded cards everywhere,
  one button shape for every action, filler adjectives.

**English and Thai** (detail: [references/languages.md](references/languages.md))

- A new product people outside the team see is designed in both from the first screen, English first, with
  a visible switch that keeps the page, the filters and the typed text.
- Language names, not flags. Thai needs its own typeface, taller lines and no letter spacing.
- Bench and read both languages.

**Reference first** (detail: [references/reference-first.md](references/reference-first.md),
[references/cook-loop.md](references/cook-loop.md))

- References carry the look, the prompt stays short. The product's screens come first; outside
  references (Inspo MCP, Awwwards MCP, [ref-library](../ref-library/SKILL.md), the browser) fill only what it leaves open.
- New page: three static variants side by side before app code. Layout before motion.
- A bar per dimension, scored by a fresh-context critic on side-by-side images. The author's own
  score never decides; a user's correction becomes a calibration offset.
- Feedback is marked-up screenshots and the build's own terms (grid, padding, hex), not "cleaner".

**Off-default** (detail: [references/off-default.md](references/off-default.md))

- Before an open creative choice, write "the default here is X", then leave X unless the case asks
  for it. Its well-known opposite is the second default.
- Start from the case's own facts; when the request is thin, from
  [`scripts/seed.py`](scripts/seed.py) (`visual`, `text`, `idea`), never from "what would be most
  interesting".
- Every choice gets a one-sentence reason from a fact about this project.
- Posters and covers: the AI look is the finish, so pick a making method and let its marks replace
  it. Interfaces keep their grid; the working parts (what must be read or pressed) stay whole.
- An escape that worked last time is the next default.

**Cutaway** (detail: [references/cutaway.md](references/cutaway.md))

- One picture in, a three.js object built from code out, opened part by part. The build runs in
  the cutaway skill; this is the method.
- **The output is an interactive page the viewer drives by hand**, never a film-only page: the
  film plays until they click; then each part's pill (or number key) opens or closes that part and
  parts combine, drag orbits, scroll zooms, double-click resets, "Play film" hands back. Build it
  with [`cutaway/manual.js`](cutaway/manual.js) and [`cutaway/interactive.js`](cutaway/interactive.js).
- **Not done until** [`cutaway/check_page.mjs`](cutaway/check_page.mjs) passes on the built page
  and the page is open in the browser. A 60 fps film with a synced score only when asked.
- A 10–12 line checklist per picture, measured: dark share ≥ 0.8 of the picture's, proportions
  within a few hundredths. A still first; stop after round 2 and wait for a yes before filming.
- Port the closest approved film 1:1 and change the body only; every beat its own camera.

## Build from a short prompt

"Create a login page" with nothing else is the request most likely to come back as a template:
centered glass card, purple gradient, "Welcome back 👋". Don't stop to ask; run this and hand
over the result with its bench.

0. **Inventory** ([workflow.md § 2](references/workflow.md#2-inventory)) whenever there is a project:
   `scripts/inventory.py . --pattern <terms>` from the project root (it writes to a temp folder, never the
   repo), plus the three-agent swarm on a large one. Every
   later step builds from what it lists: the wrapper, its theme, the tokens, the sibling screens.
   No project: say so and go on.
1. **Facts.** One line each: what the product is, who signs in or uses it, the one main action.
   From the repo when there is one (its tokens, fonts, sibling screens win). Thin request with no
   product: roll `scripts/seed.py visual`, tie it to a product with a reason, and mark every such
   fact as assumed in the hand-over.
2. **Name the defaults** for this kind of screen and ban them, before any search ([off-default.md](references/off-default.md)).
   Login: the centered card on a gradient, "Welcome back", a social-button row, purple primary. Write the look, the emblem,
   the page structure and the motion as `banned` rows ([how](references/reference-first.md#search-away-from-the-default)). List ten
   real things around the product and let `scripts/system.py design/system.toon --pick` draw the one the page is built on, and the form
   of the first screen (the goods stay in view, and their list stays familiar):
   your own "unusual" idea is the one every other run has too. Then roll `scripts/seed.py visual` for the finish.
3. **References before any pixel** ([reference-first.md](references/reference-first.md#search-away-from-the-default)). The
   product's own screens first; then 3–5 outside ones for a single screen, 9–12 for a page, searched from the real things
   the product is about, at least half from outside web galleries and two filmed for motion: web search first,
   then Inspo and Awwwards for a form or structure, never with the category's own words,
   [ref-library](../ref-library/SKILL.md) for a brand's tokens or when the product has no system of its own,
   the browser when none is connected. An approved design or an earlier build's list doesn't replace this step for what they
   leave open. Save them as `refs/R01.png`…, write one line per ref on
   what to take, and one line on what not to copy. This step is a gate: no build starts until
   `scripts/system.py design/system.toon --search` passes. A [small tool](references/design-system.md#a-small-tool-takes-the-short-way)
   takes 3 to 5 good tools as references instead and skips the search log.
   Skipping it silently is the main reason a page comes back as the stock template.
4. **Direction** ([design-system.md](references/design-system.md)), when the product has no system: the board with three
   working, moving directions (a small tool: two, still), then one question to the user. No screen is built before the answer. Freeze it and run
   `scripts/system.py`.
5. **Glance plan** ([see-first.md](references/see-first.md)): the object that says what this
   product is, the states (default, error on the field, busy), the one next press. Then list every action with its
   job and form ([actions.md](references/actions.md#1-pick-the-form-from-what-the-action-does)), and one line each for header,
   first screen, type, widths and motion ([page-structure.md](references/page-structure.md)).
6. **Build** from ready-made parts ([which](references/product-design.md#5-look-and-parts)): the default state at every width, then the error and busy states, with labelled inputs, a visible
   focus ring and 44 px targets on phones. Give every control, error and empty state its test id, and list
   them in `design/elements.toon` ([testable elements](../../software-engineer/qa/test-design/references/testable-elements.md)).
   New product with no language named: English and Thai, with the switch ([languages.md](references/languages.md)).
7. **Bench:** `uv run --script scripts/glance.py --out <dir> <page.html> --widths 390,820,1440`, with
   `<dir>` outside the repo: the system temp folder, or a scratchpad you `cd` into first (pass the
   page as an absolute path). Then `scripts/motion.py --check --out <dir> <home page>`, with nothing else heavy running.
   Exit 0 on both, or every remaining id waived with its reason.
8. **Critic:** two fresh subagents (sonnet tier: haiku critics spread 2 points on one screen), only the `-blur.png` shots in neutral
   folders, blind A/B against the previous round when there is one, plus one side-by-side
   (reference left, build right) scored for closeness. Then the same critics get the **readable** shots at all three
   widths, the action list and the film strips of `motion.py`, and score actions, composition, type, spacing, widths and
   motion (a showcase page only): blocked-out text can't show type, and a still can't show motion.
   Glance ≥ 8 of 9, "not generic" ≥ 8 and **every one of the others ≥ 7**, medians; otherwise fix the top faults, at most three rounds. The score that counts
   is the one on the version being handed over: a fix after the last critic round has not passed
   until a critic sees it.
   Save the scores as `critics.csv` and run [`scripts/verify_design.py`](scripts/verify_design.py) on the bench folder: it puts the system,
   the bench and the scores into one verdict, and [`plans`](../../plans/SKILL.md) closes on it. Scores by `self` count and are shown as such.
   Give each round's critics new names (`c1`, `c2`, then `c3`, `c4`): the verdict compares the files with the ones it
   judged last, so a re-score that writes the same rows reads as the old one.
   **Gate:** below the bar on any score, nothing is published, deployed or merged. After the third
   round, ask the user in one question: ship at the current score (name it and the faults left) or
   run another round. An earlier stop is the same question, never a silent hand-over.
9. **Hand over** the `system.py` result, the `inventory.toon` path and what was reused from it, the refs (or the tried
   sources and their errors), the bench row, the critic scores of the final version, the faults
   left, every waiver and assumed fact, and the gate answer when a score was under its bar. A new colour, radius, font or component
   that the inventory already had an answer for is a fault, not a style choice.

The benchmark for this path is [`benchmarks/thin-prompts.toon`](benchmarks/thin-prompts.toon):
re-run it after any change to these rules.

## How to use it

**Follow the working order** in [references/workflow.md](references/workflow.md): understand →
inventory → intent → build → review → hand off, with a check at the end of each stage.
Its short form:

1. Write the screen's job in one sentence. Take behavior from the source, never guess it.
2. Inventory the product's components, tokens, text styles and words before drawing, with
   `scripts/inventory.py` (and the swarm on a large project); collect references only for what it
   leaves open.
3. Show the plan as the glance first (per view: the object, how each state looks, where the next
   action sits), then the fewest words; for a new page, three static variants.
4. Build the default state first from instances and tokens, then the other states.
5. Run `scripts/glance.py`, give the blurred shots to a fresh-context critic, score, fix the top
   findings, at most three rounds. Report before/after counts and scores. A long showcase build
   runs the cook loop instead.
6. Hand off states, behavior, tokens, gaps and the element map
   ([testable elements](../../software-engineer/qa/test-design/references/testable-elements.md)) per screen.

**When building**, read the reference that matches the work before placing or writing anything:
see-first for every view, actions for every control, page structure and visual principles for layout, writing for the words that stay, interface quality for states and
controls, and [references/taste.md](references/taste.md) when the work is a page or a screen with open
style choices (classify the kind, glance before words, decide on purpose, check like a gate).
Then build with the product's own tokens and components.

**Worked example:** [examples/github-profile](examples/github-profile/README.md) is an animated
GitHub profile (SVG hero and skills panel) that runs the whole workflow end to end: brief and
kind, a v1 rejected for copying its reference, the open choices behind v2, and the render
checks that found and fixed real overflow bugs. Its `src/build.py` can be reused for other
self-contained animated SVGs.

**On Roblox**, [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio)'s `game-dev` `design-ui` sub-skill applies these rules to a game's
HUD and menus: the brief gate, Roblox's safe insets and conventions, three more review rows.

**When reviewing**, score each dimension 0–10 and say what a 10 would look like for this screen:

| Dimension | Source |
|---|---|
| Glance test: what, state, next press (blurred shots, fresh critic) | see-first.md |
| Word budget: explainers, fold words, label length (`glance.py`) | see-first.md |
| Hierarchy and emphasis | visual-principles.md |
| Alignment, proximity, white space | visual-principles.md |
| System: approved, every part cites a reference and looks like it | design-system.md |
| Actions: form fits the job, plain shape, states drawn | actions.md |
| Header and first screen: one composition, width used | page-structure.md |
| Type: roles, steps, headline breaks | page-structure.md |
| Widths: 390, 820 and 1440 each composed | page-structure.md |
| Motion: each moment has a job | page-structure.md |
| Consistency (repetition, unity, tokens) | visual-principles.md |
| Copy that stayed (labels, errors) | writing.md |
| Both languages hold up: switch, type, wrapping, no leftovers | languages.md |
| States and edge cases | interface-quality.md |
| Accessibility | interface-quality.md |
| Fit to kind, no generic look | taste.md, off-default.md |
| Closeness to the references (when there are any) | reference-first.md, cook-loop.md |

Report findings as `screen or file:location — issue → fix`, most severe first. A finding needs
a location and a concrete fix; "feels off" isn't one. Pass is 8 or higher on every row.

**When the request is vague** ("make it clean", "more professional"), pin down these before
designing, and ask about the ones the product doesn't already answer: palette, accent, body
type, display type, layout model, mood, density, and what to exclude.

## Sources

- Apple Human Interface Guidelines, [Writing](https://developer.apple.com/design/human-interface-guidelines/writing)
- Figma Resource Library, [Graphic design principles](https://www.figma.com/resource-library/graphic-design-principles/)
- [nexu-io/open-design](https://github.com/nexu-io/open-design/tree/main/skills) (Apache-2.0):
  `web-design-guidelines` (Vercel Web Interface Guidelines), `impeccable-design-polish`,
  `plan-design-review`, `design-brief`
- [Leonxlnx/cook](https://github.com/Leonxlnx/cook) (MIT): intake, target, bar and calibration,
  fresh-context critics, round ledger, pacing; scaled down from its long showcase runs
- Reference tools: [Nutlope/inspo](https://github.com/Nutlope/inspo) (MIT),
  [INSANE0777/Awwwards-mcp](https://github.com/INSANE0777/Awwwards-mcp) (MIT)
- [Nyxera0x/cutaway](https://github.com/Nyxera0x/cutaway) (MIT), on
  [whaleyxbt/claude-motion](https://github.com/whaleyxbt/claude-motion) (MIT): the picture-to-3D
  teardown method (checklist, measured density and proportions, still gate, per-beat cameras,
  timeline-synced score); the runtime stays in that skill
- See-first sources (NN/g, Norman, Healey, ISA-101 HMI, Victor, Tufte, oil-oil/oil-ui, HatchWorks,
  Font Awesome, web-asset-generator): listed in [references/see-first.md](references/see-first.md#sources)
- [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) (MIT): the method only (kind
  first, copy first, deliberate choices, checks with ids, waivers), not its kit or scripts
- [mankidev/antialgorithm](https://github.com/mankidev/antialgorithm/tree/8706a2d49511954d0d092f732eb5853497ad25fc)
  (MIT): name the default and leave it, the seed (`scripts/seed.py`, vendored unchanged), making
  methods over the AI finish, the escape becoming a default; its `rough.py` and `check.py` stay
  in that repo

The references paraphrase these sources. Re-check them when a rule seems out of date.
