# Designing a product, not only its screens

A poc proves an idea. A product also needs a reason for each choice, a path through it, a name, and a page that says what it is.
Screens come fifth here. Do the steps in order and leave the file each one names; the next step reads it.

**From a poc, system design comes first.** The product starts in a new folder from its stack's starter, and the poc's code is
evidence, not the codebase. Follow [system design](../../../software-engineer/system-design/SKILL.md): the setup questions and an
approved `ARCHITECTURE.md` come before any product code, server code included.

| Step | Question it answers | Leaves |
|---|---|---|
| 1. Review | What is wrong with it today, seen as the person using it? | the top faults, each with a picture |
| 2. System | What is it made of, where does it run, what must it never do? | requirements and `KEEP` rows in the plan's spec, `ARCHITECTURE.md` |
| 3. Decisions | Which options were open, what was taken, and why? | `design/decisions.md` |
| 4. Flow | What does the person come to do, and what happens at each turn? | the plan's `design/flow.md` |
| 5. Look and parts | Which direction, and which ready-made parts carry it? | `design/system.toon` |
| 6. Brand | What is it called, and how is it recognised? | `design/brand.md` |
| 7. Build | The hardest screen first, shown to the user, then the rest | the app and its cover page |
| 8. Test and report | Does it still do everything it did, and is it better? | `verify.md`, `report/index.html` |

An approval the user already gave still holds: a new brand or a new library builds on the look they picked.

## 1 and 2. Review, then the system

Open the running product and do its main job. Say what cost time, what was empty, what had to be remembered. Then write what the
rebuild stands on: where it runs, what a year of use costs there, what data leaves the device, the security rules of the page.
A new screen that adds a query to every save can use up a free plan that the old one never touched, so measure it again.

For a product made from a poc, or one that gains a part, stored data, sign-in or new sections, this step is
[system design](../../../software-engineer/system-design/SKILL.md), and its file is `ARCHITECTURE.md` in the plan folder.

## 3. Decisions

One table: question, chosen, instead of, why. The agent decides and writes it down; only the look and the money go to the user.
Mark which rows the user picked. Always answer these:

- **Where the parts come from.** See [the next section](#5-look-and-parts).
- **How many screens.** One per job, not one per table in the database.
- **What stays hand-made**, and why no ready part does it.

## 4. Flow

Start from moments, not pages: the end of the day with a pile of slips, the same slip twice, a phone call halfway through.
Draw one flowchart from opening the app to being done, and a table with four columns: the moment, what the person wants, what the
screen does, what it must never do. The last column becomes tests. It goes in `work/plans/<slug>/design/flow.md`, or the project's
`design/flow.md`: `track.py` starts no build task on new screens or sections without one of them. For the flowchart beside real screens in Figma, use
[`flow`](../../flow/SKILL.md).

## 5. Look and parts

Pick the direction in [design-system.md](design-system.md), then carry it with parts that exist:

1. The product's own components, when it has them.
2. A maintained library for the framework in use. For React with no system, [shadcn/ui](https://ui.shadcn.com): the code is copied
   into the project, so it can take the approved look.
3. By hand, only for what neither has. List each one in `decisions.md`.

Dialogs, menus, focus, keyboard and tables are where hand-written parts fail. What the library doesn't bring is a look: untouched,
it is the next stock template.

- **Map the approved tokens onto the library's variables once**, in one file. No colours or corners in a screen.
- **Change a size in the part or in one shared rule**, not at each use. Look at a phone again after any shared rule: it can beat the
  classes of the one part that is meant to be larger.
- **Check the page's security rules first.** Some libraries inject styles, which a strict policy blocks. Pick the variant that
  works under the policy; don't loosen the policy.
- **Add only the parts in use**, and look at what the installer added to the dependencies.
- An installer that waits for a question hangs without a terminal: close its input, give it a time limit, or write its config file.

## 6. Brand, cover and presentation

`brand.md` holds the name in each language, the mark, the colours and what each one means, the typeface, one picture worth
remembering, the voice, and what is not used. Say when a name hasn't been checked as a trademark.

- **The mark** works at 16 px and in one colour. App icon, tab icon and header use the same file.
- **The cover page** answers three things without scrolling: what this is, what it looks like in use, how to get in. It shows the
  real parts with made-up data. No customer logos, numbers or promises that nobody can check.
- **A tool only a team uses** may skip the cover. Write that in `brand.md` with the reason.
- **To present it**, build the [local report page](#7-and-8-build-test-report) from the cover, before and after pictures and the flow. A banner or share picture comes from
  [`banner-design`](../../banner-design/SKILL.md).

## 7 and 8. Build, test, report

Build one screen with real content, the busiest one, and look at it at every width and in every language before the next.
The old product's tests run against the new one. When one fails, find out whether the layout moved or the product broke before
changing the test. Then bench, score and run the check with `--product`:

```bash
uv run --script scripts/verify_design.py <dir> --src <styles> --product [--rework]
```

**The report is a local page**, `work/plans/<slug>/report/index.html`, in the product's own brand. It opens from disk with no
connection: pictures and fonts sit beside it, and it links the plan's own files. Bench it like any other page and give the user
the path. Don't upload it to a hosting or sharing service, a private one included, unless the user asks for that.

It gives before and after, what the agent decided alone, who scored it, what got worse, and what nobody has tried yet.
