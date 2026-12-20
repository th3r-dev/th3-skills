# How to work

The order every design task follows, from a single button to a full flow. Each stage ends with
a check. When a check fails, fix that stage before moving on; a problem carried forward is
harder to find later.

## 1. Understand

- **Who and where.** Who uses this screen, on which device, in what situation (at a desk, on
  the move, under time pressure). This sets density, tone and target size.
- **The kind.** Tool, product app, tech page or business page ([taste.md](taste.md#1-classify-the-work-first)).
  It decides what may lead the screen and whether effects belong at all.
- **The job.** One sentence: "On this screen, a <role> can <do what> so that <outcome>."
  If you can't write it, ask before designing.
- **Behavior from the source.** Take actions, validation, messages and role gates from the
  app's code, the spec, or the user. Never invent business rules.

Check: the one-sentence job is written down, and every open question is asked or answered.

## 2. Inventory

Nothing is drawn, no reference is pulled and no variant is made before this stage is written down.
A redesign of something that already exists (an alert, a table, a form) starts from how the project
already does it, not from a fresh look.

**Scan.** From the project root (it reads only inside the working directory and writes `inventory.toon` to `<temp>/design-inventory/<project>`, or `--out` inside the working directory or a temp folder):

```bash
cd <project-root> && uv run --script <design>/core/scripts/inventory.py . --pattern <terms>
```

`<terms>` are the library's own names for the thing being designed, taken from `stack`
(`swal,sweetalert` for sweetalert2, `toast` for react-toastify, `Modal` for react-bootstrap). It
writes `inventory.toon`: the UI stack, design config, token files, fonts, component folders, and for
the pattern its wrapper files (shared first), its style overrides and the files that use it most.

**Swarm** when the scan is not enough to name every element: more than one app or package in
`stack`, more than 300 files in `components`, or `site_total` over 50. Send three read-only agents in
one message, cheapest tier (haiku), same brief prefix (the `inventory.toon` path, the screen's
one-sentence job), each with one question:

| Agent | Reads | Returns |
|---|---|---|
| system | `config`, `tokens`, `fonts` | palette, radius, spacing and type scale as names with `file:line` |
| pattern | `wrappers`, `styles` | the wrapper's API (functions, options, defaults), how it is themed, what it can't do yet |
| siblings | the top 3–5 `sites` | how the product already shows this pattern: icon, title, body, buttons and their order, wording |

Done check for each: at most 30 lines, every claim carries a `file:line`, no suggestion of new
design. Append their answers to `inventory.toon` as `reuse` rows (`element,source,file:line`).
A small project skips the swarm and reads the same files inline.

Then read before you draw:

- Components, variables (color, spacing, radius), text styles, effect styles.
- The term list and capitalization in the existing screens.
- Sibling screens in the same section: the new screen must look like them.
- Platform: Apple HIG, Material, or web, and the frame sizes the product already uses.
- References for whatever the product leaves open: 9–12 for a new page, 3–5 for a part, with a
  shot list of what to take from each ([reference-first.md](reference-first.md)).

Missing pieces are a list to show the user, not values to invent. Ask before adding tokens or
components. When the product has nothing at all, use the [defaults](visual-principles.md#defaults-when-the-product-has-none)
and say so.

Check: `inventory.toon` exists, and you can name the component, token and text style for every
element you plan to place, with its `file:line`. An element with no source is a gap you show the user.

## 3. Intent before pixels

Write the plan as text and show it:

- Content order, most important first.
- The one focal point, and every action with its job and form ([actions.md](actions.md)).
- Header, first screen, type, widths and motion, one line each ([page-structure.md](page-structure.md)).
- The states: default, empty, loading, error, long content (see [interface-quality.md](interface-quality.md)).
- Any flow as `[step] → <decision?> --True--> [step]`.
- The visible text, in the product's words (see [writing.md](writing.md)), written before the layout.
- Every style choice the product leaves open, with its options and one sentence on the pick
  ([taste.md](taste.md#3-decide-open-choices-on-purpose)).

For a new page or a redesign, turn the plan into **three competing static variants** on one
page (desktop and phone) before any app code, and let the user pick
([cook-loop.md](cook-loop.md#2-target-before-code-three-variants)).

Check: the user agrees with the plan, or the request already fixed it. Skip the wait for a
one-element change.

## 4. Build

- Smallest version first: the default state of one screen. Then add the other states.
- Layout before motion: no animation until the static layout holds at every width; then add
  motion from reference recordings ([cook-loop.md](cook-loop.md#4-layout-first-motion-second)).
- Instances of components, never detached copies. Values bound to tokens.
- Auto layout, so the screen survives long text and resizing.
- Clear layer names: `Role ▸ Menu ▸ Screen` for screens, the component's name for parts.
  No `Frame 123`, no `Group 7`.
- Write only where the user pointed you. Experiments go on a duplicated page.

Check: no raw values, no detached instances, no default layer names.

## 5. Review

1. Take one screenshot of the result.
2. Score it with the review table in [SKILL.md](../SKILL.md#how-to-use-it). With references,
   score side by side (reference left, build right) by a fresh-context critic, not by the author;
   apply any calibration offset the user gave ([cook-loop.md](cook-loop.md#6-critics)).
3. Fix the highest-impact findings. A few decisive fixes beat many small nudges.
4. Take one more screenshot and score again. Stop at a pass or after three rounds, and report
   what still fails rather than looping.

Report scores and the remaining findings, never just "done".

## 6. Hand off

For each screen, the developer gets:

- **States**, each one designed, not described.
- **Behavior**: branches, alert texts and their exits, role gates, where each action leads.
- **Tokens and components used**, so nothing has to be measured from pixels.
- **Element map**: `design/elements.toon`, one row per element a test or a person acts on, with its id, role,
  message and states ([testable elements](../../../software-engineer/qa/test-design/references/testable-elements.md)).
  The id is chosen here, not by whoever writes the test.
- **Edge cases**: long text, empty data, slow network, no permission.
- **Gaps**: anything still a placeholder, missing a token, or decided "for now".

## Habits

- Change one thing at a time when fixing, so you know which change helped.
- Keep the user's content, brand and intent. Restyling that wasn't asked for is a finding
  against you, not an improvement.
- Old versions are kept beside the new one, never deleted.
- Real data shapes, not lorem ipsum: realistic names, lengths and numbers. Mock data in
  anything public.
- A rule that blocks the user's request gets raised once, with the reason. If they still want
  it, build what they asked.
