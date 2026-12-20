# See first, understand first

A screen explains itself by what it shows, not by what it says. Someone glancing at it should
know three things before reading a word: **what this is**, **what state it is in**, and **what to
press next**. Text is for the few facts a picture can't carry: a name, a number, an address, the
verb on the one button.

This sits above [writing.md](writing.md): writing decides how a word reads once it has earned its
place; this file decides whether it gets a place at all.

## The rules

| Id | Rule | Instead of |
|---|---|---|
| `object` | Show the thing itself: the device, its screen, its tray, the file, the page. The real object with its real state is the interface. | A card with the object's name and a paragraph about it |
| `state` | State is drawn: fill level, lit or dark, a moving part, a colour **plus** a shape or icon. One glance, no sentence. | "The printer is not answering. Check that…" |
| `one-next` | One next action per view, the most visible pressable thing on it, placed where the eye lands after reading the state. | Three equal buttons, or the action hidden in a sentence ("scan again to find it") |
| `afford` | What can be pressed looks pressable, in the form its job asks for ([actions.md](actions.md)), not a box around everything; what can't, doesn't. Dragging shows a handle, a list shows that it scrolls. | "Click a card to open it", "Tap here to change" |
| `in-place` | Feedback happens on the thing that was touched: it presses, spins, fills, ticks. | A toast or paragraph somewhere else saying it worked |
| `on-demand` | Details live one step away: hover, a disclosure, a sheet. The default view keeps only what the next decision needs. | Paths, file names, IDs and settings summaries on the main view |
| `once` | A fact appears once per view. The status in the header is not repeated in a banner and a list row. | The same address in the title, the alert and the hint |
| `words` | Labels are 1–3 words. A sentence on screen needs a reason only a sentence can carry: an error's fix, a destructive confirmation, a legal line. | Helper paragraphs, subtitles that restate the title, "This page lets you…" |
| `named` | Fewer visible words never means fewer accessible names: icon buttons get `aria-label`, drawn state gets text in `role="img"` / `aria-live`. | An unlabeled icon |

| `redundant` | Every state is encoded twice: a colour **and** a shape or icon, plus a 1-word state label. The same state looks the same everywhere. | Colour alone; "Offline" red on one screen and grey on another |
| `quiet-base` | A neutral base; saturated colour, size and motion are spent only on what deviates or needs action, so a fault is the only thing that pops. One distinguishing feature per state, never a combination to search for. | Every card coloured; red used for brand and for errors |
| `range` | A quantity shows where it sits in its range (bar with the normal band, a sparkline next to the number), not a bare number or a sentence. | "Toner is at 18%, which is low" |
| `labels-stay` | Icon controls keep a short visible label unless the icon is universal (home, print, search, close); never hover-only. Cut prose, not labels. Arrows, dots and colour chips are never universal. | A row of bare icons; "Find" hidden in a tooltip; a ↓ / ↑ pill as the only difference between two tiles |
| `pairs` | Events or settings that come in pairs (in / out, on / off, press / release) sit in one object as two labelled rows. | Two look-alike tiles side by side |
| `icons` | Icons come from **Font Awesome Free**, one family per product: inline its SVG (`aria-hidden`, the control carries the name) when the app is offline or bundled, credit "Font Awesome Free, CC BY 4.0" once in the project's credits. Favicons, app icons and OG images come from [web-asset-generator](https://github.com/alonw0/web-asset-generator). **Never emoji or unicode pictographs** (⟳ ⌂ × ✓ ▸ ←) as icons. | Emoji status dots, ✕ close buttons, ▸ disclosure arrows |
| `agent-visible` | A UI where an agent acts shows what it is doing now, progress, the result of every command in place (with the fix on failure), and keeps pause, undo and override one press away. | A spinner and a paragraph afterwards |

## Schematic, not decorated

"Schematic UI" here means the family of process-mimic and synoptic displays (ISA-101 high
performance HMI): draw the object or system's structure, organized around the task, on a quiet
base where only abnormal state is saturated. Draw the printer's screen, the cable, the page on the
glass; do not paint a mood picture. Start a direction from an object or material, never from an
adjective (oil-ui's method). Shown is not decorated. A drawing earns its place by carrying state or being pressed; an
illustration that only fills space is still slop.

## Working order

1. **Sketch the glance first.** For each view write three lines: what this is (the object), its
   states (how each one looks), the next action (where it sits). No sentences yet.
2. **Draw the states.** Every state from [interface-quality.md](interface-quality.md) gets a look:
   default, empty, loading, error, offline, busy. An empty state shows the empty object (an empty
   tray, a blank page) and the one button that fills it.
3. **Add the fewest words.** Names, numbers, the verb on the button. Then try deleting each
   remaining word: if the screen still passes the glance test, it goes.
4. **Move the rest one step away**, under `on-demand`: troubleshooting, paths, help.

## The glance test (the check)

Run [`scripts/glance.py`](../scripts/glance.py) on every view at phone, middle and desktop width:

```bash
uv run --script scripts/glance.py --out work/glance <url> [<url> ...]   # --out must sit inside the current folder
```

It writes a normal and a **text-blurred** screenshot per view and a `glance.toon` with the counts.
Budget per view: **0 explainer blocks** (a non-control element of 9+ words), **≤ 40 words above
the fold**, **≤ 3 words per control label**. Over budget is a finding, not an automatic fail: a
waiver names the sentence and why only a sentence works.

Then a **fresh-context critic** (never the author) gets only the blurred screenshots and answers,
per view:

1. What is this screen for?
2. What state is it in (fine, busy, broken, empty)?
3. What would you press next, and where is it?

Score each 0–3 against the truth the author wrote in step 1 (0 wrong, 1 vague, 2 right,
3 right and immediate). Pass is **8 of 9** per view. A miss names the rule (`state`,
`one-next`, …) and the fix. Run it **blind A/B** when there is a before: neutral folder names,
the critic doesn't know which is the redesign.

Lesson from the first benchmark: cutting words while demoting the strongest state signal made a
broken-printer page *harder* to read (glance 8 to 6). `once` removes repeats, never the loudest
carrier of a blocking state; a blocking state keeps the largest high-contrast surface.

Lesson from clacket: two tiles that differed only by an arrow pill (↓ / ↑) were scored "clear" by
the blind critic and were not understood by the owner. A direction arrow is not a state, and a
pair of events (plugged in / unplugged, press / release) belongs **inside one object** as two
labelled rows, each with its own icon (plug-check / plug-xmark) and a word. The owner's read
outranks the critic's: record every correction like this one as a calibration note here, and
treat a critic "clear" on a bare arrow, dot or colour as unverified.

## Sources

- NN/g, [10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) (visibility of system status, recognition over recall, minimalist design) and [smart device best practices](https://www.nngroup.com/articles/smart-device-best-practices/) (state on the overview, colour + icon + text per state, confirm every command)
- NN/g, [Icon usability](https://www.nngroup.com/articles/icon-usability/): labels stay on all but universal icons
- Don Norman, [Signifiers, not affordances](https://jnd.org/signifiers-not-affordances/): a cue no one perceives does nothing
- C. Healey, [Perception in visualization](https://www.csc2.ncsu.edu/faculty/healey/PP/index.html): one preattentive feature per target
- ANSI/ISA-101.01 high performance HMI, summarized in vendor notes: grey base, saturated colour only for abnormal state, analog ranges, overview then detail
- Bret Victor, [Magic Ink](https://worrydream.com/MagicInk/): information software is graphic design; interaction is a cost
- E. Tufte, [Sparklines](https://www.edwardtufte.com/notebook/sparkline-theory-and-practice-edward-tufte/): word-sized graphics beside the number
- [oil-oil/oil-ui](https://github.com/oil-oil/oil-ui) (MIT): start from an object or material, not an adjective; directions that differ in substance; a subtraction pass by an isolated reviewer
- HatchWorks, [AI agent design best practices](https://hatchworks.com/blog/ai-agents/ai-agent-design-best-practices/): autonomy stays visible and interruptible; turned here into visible state instead of explanation
- [Font Awesome Free](https://github.com/FortAwesome/Font-Awesome) (icons CC BY 4.0, fonts OFL 1.1, code MIT); [alonw0/web-asset-generator](https://github.com/alonw0/web-asset-generator) (MIT)

## Report

Before and after per view: words, fold words, explainers, longest label, glance score. A
redesign that drops words but fails the glance test is worse, not better: report it as such.
