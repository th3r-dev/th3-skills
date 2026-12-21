# Benchmark: does a brief beat your own words?

One fictional gold shop, the same facts every time ([facts.md](facts.md)), the same model for every page.

**What it means for you**

- **Fixing something that exists:** say it in your own words with the hook on. The pages scored higher, 33.9 against 29.7,
  and you learn the words for next time. It took about 38 seconds longer and cost about $0.21 more per run.
- **Handing a repair to another AI:** let the skill write the prompt. Those pages scored higher too, 35.0 against 32.3.
- **Designing something new:** say it in one plain sentence and give the facts. Long briefs scored lower in all three rounds.
- **Know the word, and you have more control:** one sentence with exact words from the subject scored a little higher than
  the plain sentence, and much higher on originality (8.5 against 6.0 out of 10).

| Test | Your plain words | With a brief |
|---|---|---|
| New page, round 1: the brief also chose the layout | **38.0** | 33.3 |
| New page, round 2: the brief left the layout open | **37.3** | 30.8 |
| New page, round 3: a long prompt written without reading the skill | **37.3** | 33.5 |
| Repair of a weak page, handed to another AI | 32.3 | **35.0** |

| Test | Your plain words | One sentence with the right words |
|---|---|---|
| New page, round 4 | 35.3 | **36.8** |

Average score out of 50. Each figure in these two tables is two pages, each scored by two reviewers.

## Before and after: the hook off, then on

The same message in the same project, three runs each: `this page look slop, button weird, gold not pop, fix it`

| | Hook off | Hook on |
|---|---|---|
| Page score, out of 50 | 29.7 | **33.9** |
| Time | **75 s** | 113 s |
| Cost per run | **$0.40** | $0.61 |
| Says how it read your words | no | yes |
| Explains the technical words | no | up to 3 |
| Gives you a better sentence to use | no | yes |

**Hook off**

| Run 1: 29.0 | Run 2: 34.3 | Run 3: 25.7 |
|---|---|---|
| ![Dark red page with white filled Reserve buttons](shots/hook-off-1.jpg) | ![Near-black page with a red price column](shots/hook-off-2.jpg) | ![Red page with a price table and no large bar](shots/hook-off-3.jpg) |
| [Full reply](replies/hook-off-1.md) | [Full reply](replies/hook-off-2.md) | [Full reply](replies/hook-off-3.md) |

**Hook on**

| Run 1: 29.7 | Run 2: 33.0 | Run 3: 39.0 |
|---|---|---|
| ![Dark red page with thin outlined Reserve buttons](shots/hook-on-1.jpg) | ![Dark red page with a large 1 oz bar and ivory buttons](shots/hook-on-2.jpg) | ![Red page where you pick one of four bars and use a single Reserve button](shots/hook-on-3.jpg) |
| [Full reply](replies/hook-on-1.md) | [Full reply](replies/hook-on-2.md) | [Full reply](replies/hook-on-3.md) |

What the user gets at the end of the reply, from run 3:

> - "button weird": **visual hierarchy**. This is the order in which things get noticed. Name the main action, and
>   everything else gets quieter.
> - "gold not pop": **tonal contrast**. This is the difference between light and dark. Ask for a darker background, and the
>   gold looks brighter.
>
> **Say it next time:** "Fix the visual hierarchy on this page: one main reserve button. Raise the tonal contrast behind the
> bars, and keep gold as a reserved accent for the metal only."

**Read the lead with care.** Run 3 carries most of it. Without that run the hook-on average is 31.3. Run 3 also changed how
reserving works: you pick a bar first, then press one button. Its reply says so, but the user hadn't asked for it.

### The first version of the hook lost

It made the AI write itself a full brief before the repair. Two runs each, scored by two reviewers:

| | Hook off | Hook on, first version |
|---|---|---|
| Page score, out of 50 | **34.0** | 30.8 |
| Time | **73 s** | 96 s |
| Cost per run | **$0.40** | $0.55 |

| Run 1 | Run 2 |
|---|---|
| ![Red page with a darker price column and thin outlined Reserve buttons](shots/hook-first-version-1.jpg) | ![Near-black page with thin outlined Reserve buttons at the far right](shots/hook-first-version-2.jpg) |
| [Full reply](replies/hook-first-version-1.md) | [Full reply](replies/hook-first-version-2.md) |

Both briefs settled on quieter buttons, and reviewers found the thin outlines too weak. So the hook no longer asks for a
brief: the AI works from your own words and explains the terms at the end. The two hook-off pages here are runs 1 and 2
above, scored again by new reviewers. Compare scores inside one table, not between tables.

## New page

The request, word for word: `design an landing page to represent an gold product and price`

**Your plain words**

| Page 1 | Page 2 |
|---|---|
| ![Four gold bars in a row with prices under each, on pale blue](shots/plain-1.jpg) | ![Four larger gold bars in a row with prices, and one yellow Reserve button](shots/plain-2.jpg) |

**Round 1, with a brief** ([prompt](prompts/r1-brief.txt))

| Page 1 | Page 2 |
|---|---|
| ![Grey page with one bar, then a price table with a black button on each row](shots/r1-brief-1.jpg) | ![Red page with one bar, then a price table with a red button on each row](shots/r1-brief-2.jpg) |

The brief listed the sections and asked for a button on every row. Nobody had asked for that, and both pages came back as
the usual template.

**Round 2, with the layout left open** ([prompt 1](prompts/r2-brief-1.txt), [prompt 2](prompts/r2-brief-2.txt))

| Page 1 | Page 2 |
|---|---|
| ![Red header and a price table with small flat bars](shots/r2-brief-1.jpg) | ![Pale blue page with one bar on its certificate and a blue button](shots/r2-brief-2.jpg) |

Taking the layout out didn't help, so it wasn't the only cause. The long list of rules remained.

**Round 3, a long prompt** ([prompt 1](prompts/r3-long-1.txt), [prompt 2](prompts/r3-long-2.txt))

| Page 1 | Page 2 |
|---|---|
| ![Page with a size picker and visible placeholder text](shots/r3-long-1.jpg) | ![Page with one bar drawn like a technical drawing](shots/r3-long-2.jpg) |

This round was meant to test passing the plain sentence through. The hook's reminder told the AI to skip the skill for
open design, so it wrote long prompts of its own. The reminder is fixed.

**Round 4, one sentence with the right words** ([sentence 1](prompts/r4-words-1.txt), [sentence 2](prompts/r4-words-2.txt))

| Page 1: "guilloche line work taken from the certificate" | Page 2: "show the rough cast surface" |
|---|---|
| ![Pale green page with a woven-line certificate and a small gold bar](shots/r4-words-1.jpg) | ![Grey-blue page with one large rough cast gold bar](shots/r4-words-2.jpg) |

The skill offered these sentences under "Say it next time". Page 1 was the most original of all, but its gold bar is small.

## Repair, handed to another AI

The request: `this page look slop, button weird, gold not pop, fix it`, starting from round 2's page 1, the lowest score.

**Your plain words**

| Page 1 | Page 2 |
|---|---|
| ![Dark red page, one glossy bar above a price table](shots/fix-plain-1.jpg) | ![Dark red page with a price table and small bars](shots/fix-plain-2.jpg) |

**With a brief** ([prompt 1](prompts/fix-brief-1.txt), [prompt 2](prompts/fix-brief-2.txt))

| Page 1 | Page 2 |
|---|---|
| ![Dark teal page with four large cast gold bars and prices under each](shots/fix-brief-1.jpg) | ![Dark green page with four gold bars in proportion and green buttons](shots/fix-brief-2.jpg) |

The brief named the faults: bars too small and flat, and buttons nearly the same yellow as the gold.

## All scores

| Page | Reviewer A | Reviewer B |
|---|---|---|
| Round 1: plain 1, plain 2 | 40, 38 | 39, 35 |
| Round 1: brief 1, brief 2 | 30, 34 | 32, 37 |
| Round 2: plain 1, plain 2 | 36, 39 | 36, 38 |
| Round 2: brief 1, brief 2 | 28, 34 | 29, 32 |
| Round 3: plain 1, plain 2 | 37, 36 | 39, 37 |
| Round 3: long 1, long 2 | 33, 35 | 32, 34 |
| Round 4: plain 1, plain 2 | 36, 36 | 35, 34 |
| Round 4: words 1, words 2 | 34, 38 | 40, 35 |
| Repair: plain 1, plain 2 | 33, 32 | 34, 30 |
| Repair: brief 1, brief 2 | 36, 37 | 36, 31 |

| Page, hook test | Reviewer A | Reviewer B | Reviewer C |
|---|---|---|---|
| Hook off 1, 2, 3 | 28, 37, 26 | 29, 31, 27 | 30, 35, 24 |
| Hook on 1, 2, 3 | 30, 32, 40 | 31, 34, 37 | 28, 33, 40 |
| First version: off 1, off 2 | 29, 36 | 34, 37 | |
| First version: on 1, on 2 | 28, 27 | 38, 30 | |

New reviewers for every test. They saw only screenshots under neutral letters, in a different order each.

## What this can't show

- It is one subject, two or three pages per side and AI reviewers, not customers. Reviewers differed by up to 10 points on
  the same page.
- The new-page rounds reuse the same two plain pages, so those four results are not independent.
- Reviewers judged pictures. Nobody clicked through the pages.

## Run it again

1. Copy `facts.md` as `FACTS.md` into an empty folder for each page.
2. Plain side: give a fresh session the request, then "Facts are in FACTS.md. Write one self-contained file, index.html, in this folder."
3. Brief side: ask a session with this plugin to "write a prompt for another coding AI:" plus the request, and give the
   result to a fresh session without the plugin.
4. Hook test: run the message in copies of the project with the plugin on. Put an empty `.no-prompt-brief` file in the
   hook-off copies.
5. Take screenshots with `design/core/scripts/glance.py --widths 390,820,1440`.
6. Rename them to neutral letters. Ask two or three fresh sessions to score each page 1 to 10 on product, price, hierarchy, craft and
   originality.

Pages were built with Claude Opus and scored with Claude Sonnet on 21 December 2026.
