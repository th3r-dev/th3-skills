# Page structure: header, hero, type, widths and motion

Good art on a weak page still looks unfinished. Decide these five before CSS, one line each in the plan, for every
kind of view. A tool keeps them quiet; a showcase page spends more on them.

## 1. Header

- It answers: whose site, where am I, what else is there, what can I do. A name on the left and one button on the
  right answers two of the four.
- It is the quietest part: on the page's own ground, 56–84 px high, plain text links, one action at most. No texture, pattern,
  heavy bar or object. Take its height and spacing from a reference ([design-system.md](design-system.md)).
- The name can carry character in its lettering, not in a frame around it.
- The current place is marked. Language, search and account have a fixed home.
- On a phone, show what fits and put the rest behind one labelled control, or move main navigation to the bottom edge.
- It may belong to the hero (over the art, part of the headline row, a side rail) when the page is a showcase. Say what
  it does on scroll: stay, shrink or leave.

## 2. Hero and first screen

- One composition, not a stack. Text, art and the action share a line, an edge or an overlap. "Headline, button, band of
  art" stacked to the left is the default here; text left and picture right is the second.
- The art takes part: it runs behind the type, bleeds off an edge, reacts, or is itself the thing to press.
- **Use the width.** On a wide screen nothing may leave half of the page empty for a quarter of the screen by accident.
  Empty space is planned: it isolates one thing and has an edge.
- The next section or the action shows before scrolling at 390 × 844 and 1440 × 800.
- Short views (sent, not found, empty) get a composition for the whole screen: centre it, fill it, or put the art and the
  message side by side. The same band with a heading under it on three views is a template.

## 3. Type

- Name two roles: display and text. One family can do both when its display size is a different cut, width or weight.
- At least five steps in use, with a clear jump: body, label and caption differ by size and weight or colour, and the
  display size is 3–6 times the body on a showcase page, 1.5–2.5 times in a tool.
- Fluid sizes combine `rem` and the viewport, `clamp(2rem, 1rem + 4vw, 4.5rem)`, so zoom still works; the largest is at most
  2.5 times the smallest.
- Set each headline by hand at 390 and 1440: where it breaks, what sits on its baseline. Reading text 45–75 characters.
- English and Thai are checked together ([languages.md](languages.md)).

## 4. Widths

- Start from the content: `grid` with `minmax()` and `auto-fit`, wrapping rows, container queries for parts that live in
  several places. A breakpoint goes where the content breaks, not at a device size. One breakpoint for a whole site
  usually means the middle was never looked at.
- **Each width is a composition**, not the desktop stacked. Write what changes: order, what leads, what becomes a swipe row or
  a sheet, where the main action sits (within thumb reach on a phone).
- Look at 320, 390, 820, 1440 and 1920. At 820, two columns that each hold 30 characters is a fault. At 1920, the page has a
  maximum width or a reason to fill it.
- `hover` only behind `@media (hover: hover)`. Use `dvh`, not `vh`, for full height. Respect safe areas.

## 5. Motion

Motion is designed with the layout and built after it. It has three jobs; a moment with none of them goes.

| Job | Example | Length |
|---|---|---|
| Answer a press | The button tightens, the tick draws itself | 80–200 ms |
| Show where something went | The card grows into its page, the row slides out, a sheet rises from its button | 200–350 ms, leaving faster than arriving |
| Say what the product is, once | The cloth weaves itself in on first load, the ferry crosses as you scroll to it | up to 1.2 s, never blocking a press |

- A tool uses the first two. A showcase page has **one idea** of movement taken from how its subject really moves, used in
  four places: it opens the page, answers the pointer, carries the visitor into a project and back, and switches the language.
  A bus sign winds; a flap lifts. A hover zoom of 3%, a fade on scroll and cards flying into a grid are the defaults here.
- The pictures move by their own parts: the boat rocks, the bars grow. Scaling the whole picture is not that.
- The idea is researched and filmed ([reference-first.md](reference-first.md#search-away-from-the-default)), shown running on
  the direction board, picked by the user, then frozen as `motion` rows in `design/system.toon`.
- Enter with ease-out, leave with ease-in. Three durations and two curves as tokens.
- Move `transform`, `opacity` and `clip-path`. View Transitions for page to page, with a plain page change as the fallback.
- **Reduced motion is a calm version, not a dead one**: no travel, turning or zoom, but a short fade on load, page change and
  press. `* { animation: none }` fails. Say in the hand-over that the computer's "Reduce motion" setting hides the rest: an
  owner who has it on sees the calm version and may call the page boring.
- Content is there without the animation: nothing waits for JavaScript to become visible.

Film the result with `scripts/motion.py --check`. A still can't show motion, so a score given from stills says nothing about it:
the critic gets the strips too.

## Check

| Id | Finding | By |
|---|---|---|
| `empty-side` | Content stacked on the left, the right half empty for a quarter of a wide first screen | `glance.py` |
| `overflow` | Sideways scroll | `glance.py` at every width |
| `header-jobs` | The header leaves out where am I or what else is there, with no reason | critic |
| `hero-stack` | Header, art, text and action are only stacked | critic |
| `type-steps` | Fewer than five steps, or display and body look alike | critic, on the readable shots |
| `middle-width` | 820 is only a squeezed desktop or a stretched phone | critic |
| `no-motion` | The system has no `motion` row for load, hover or go, or one cites no reference | `system.py` |
| `still-load`, `still-hover`, `hard-cut` | Nothing moves as the page opens, no picture answers the pointer, or a card swaps the page in one frame | `motion.py --check` |
| `no-rest` | The page still travels on load under reduced motion | `motion.py --check` |
| `motion-default` | The movement could open any other site | critic, on the strips |

Sources: Chrome, [responsive design](https://developer.chrome.com/docs/modern-web-guidance/guides/css/responsive-design) and
[fluid scaling](https://developer.chrome.com/docs/modern-web-guidance/guides/css/fluid-scaling);
[web.dev, fluid type](https://web.dev/articles/baseline-in-action-fluid-type);
[Material, duration and easing](https://m1.material.io/motion/duration-easing.html);
[Fluent 2, motion](https://fluent2.microsoft.design/motion). Lengths are this skill's defaults, inside the ranges those give.
