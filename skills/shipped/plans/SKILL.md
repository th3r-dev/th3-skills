---
name: plans
description: >-
  Plan the work, then do it: one orchestrator that takes a request from a plan to a tested result with a report
  anyone can read. Three kinds of request: (1) an idea to prove, a PoC; (2) a large request, where the riskiest idea
  is proven first and the rest is split into subtasks and worked one by one; (3) a change to a shipped feature, which
  starts from a change spec (what it does today, what changes, what must not). A PoC that becomes a product, or a
  change that grows the system, gets system design before any code: setup questions, an approved architecture, the
  user flow, then one part at a time. Tests are designed and their evidence checked with the qa skill. Asks once
  whether a ticket is wanted, and the default is no: tasks and results are then
  tracked in the project, in work/plans/<slug>/REPORT.md, with no GitHub setup. With a ticket it ends in a PR.
  Use WHENEVER the work is "plan this", "plan then build", "design then build", "break this down", "split into
  subtasks", "big feature", "change how X works", "change request", "write a spec for this change", "prove this works",
  "is this feasible", "build a PoC", "prototype", "spec-driven", "track the tasks", "continue the plan", "set up the
  team and build it", "turn the PoC into a product", "เอา PoC ไปทำจริง", "วางแผนแล้วทำ", "แตกงานย่อย",
  "แก้ฟีเจอร์เดิม", "is this duplicated work", "what does the rework remove", "งานซ้ำ", "ทำ PoC", "พิสูจน์ว่าไอเดียนี้เวิร์ค".
  Read the sub-skill's SKILL.md before acting.
---

# plans: plan the work, then do it

One request in, a tested result and a readable report out. `plans` is the router; the step-by-step engine is
[`poc-spec-driven-builder/SKILL.md`](poc-spec-driven-builder/SKILL.md). Each phase hands off to the
th3-skill that already owns that job, so nothing here re-implements what another skill does.

## Before anything else

1. **Continue or start?** Run `T list`. A line that says `ARCHITECTURE NEXT`, `DESIGN NEXT` or `DESIGN NEVER CHECKED`
   comes before the request itself: tell the user and do that step first, except that a closed plan the request
   turns into a product stays closed: [`--from` it](#from-a-poc-to-a-product). When a plan already covers the request, read its `REPORT.md` and carry on from
   `T next <slug>`; don't start a second one. `T` is `uv run --script <plans>/scripts/track.py`.
2. **Which kind?**

   | The request | Kind | What is different |
   |---|---|---|
   | an idea nobody has proven yet | `poc` | proves one thing, then stops |
   | several parts that could ship on their own, or too big for one sitting | `large` | the riskiest idea is task 1 and nothing else starts until it is proven; the rest is split into subtasks |
   | new behaviour for something users already have | `change` | starts from [`templates/CHANGE.md`](templates/CHANGE.md) instead of an SRS; what must not change gets its own tests |

   A poc the user keeps is a new `large` plan `--from` it ([below](#from-a-poc-to-a-product)), never a `change` on a copy.

   **Does the system grow?** `init` asks too, because `start` acts on it: `grows` (a part, stored data, sign-in or roles,
   deployment or new sections) or `same`. A throwaway poc answers `same`, since nothing in it is kept. A plan that grows,
   whatever its kind, gets [system design](../software-engineer/system-design/SKILL.md) before its first build task.
   A new request added to a finished plan says it too (`T add ... --system same|grows`). When the answer changes on the
   way, say it with `T system <slug> grows --why "<what>"`. After a change from `same`, on a finished plan, or with
   `T add --system grows`, `ARCHITECTURE.md` and the design check count as stale until each one changes (for the design
   check: bench again, score, verify). Saying it for the first time on a running plan, or saying it again, marks
   nothing: update them all the same.

   A bug fix, or a change that is clear and fits in one file, needs no plan: use
   [`flow-coder`](../software-engineer/flow-coder/SKILL.md). When it changes how a screen looks, start at
   [`design`](../design/SKILL.md) instead, however small it is.

   **And its screens?** `init` asks, because `close` acts on it: `none` (no UI), `same` (a UI is used and looks as before),
   `new`, or `rework` (it looks different after). For `new` and `rework`, [the design phase](#screens-are-designed-not-only-built)
   is part of done.
3. **Ask about the ticket, once.** "Do you want a ticket for this? If not, I'll track it in `work/plans/<slug>/REPORT.md`
   in this project." Skip the question when the user already said, or another skill started this one (then: no ticket).
   No answer possible means no ticket.

   | Answer | Tracking | Ends with |
   |---|---|---|
   | **No** (default) | `work/plans/<slug>/`, no GitHub, Jira or `gh` needed | the report, and commits on a local branch when the project uses git. Nothing is pushed |
   | **Yes** | the same report, plus one ticket in GitHub Issues, Jira or Monday.com | the report, the ticket and a PR |

## The phases

| Phase | Read + route to | Engine step | Output |
|---|---|---|---|
| 0 · Set up | the three checks above; [`agent-kit cost`](../agent-kit/cost/SKILL.md) when agents will be spawned | 0–0.5 | `work/plans/<slug>/` with `REPORT.md` |
| 1 · Clean the requirement | [`design`](../design/SKILL.md) when there are real screens or flows; the engine writes the SRS or the change spec, and a council pressure-tests it | 1–2.2 | `SRS.md` or `CHANGE.md` |
| 2 · System design: from a poc, a system that grows, or a large plan with new screens | [`system-design`](../software-engineer/system-design/SKILL.md), then [`design`](../design/SKILL.md) for the flow | 2.4 | `ARCHITECTURE.md`, `design/flow.md` |
| 3 · Build and test | [`qa test-design`](../software-engineer/qa/test-design/SKILL.md) for the cases, [`flow-coder`](../software-engineer/flow-coder/SKILL.md) for all code, [`devops`](../software-engineer/devops/SKILL.md) for infra, [`qa evidence`](../software-engineer/qa/evidence/SKILL.md) for the proof | 2.5–4 | the subtasks, `TEST_PLAN.md`, `flow.md`, `qa/verify.md` saying PASS |
| 4 · Hand over | the engine closes the plan; with a ticket it also opens the PR | 5–6 | `REPORT.md`; the PR when there is a ticket |

The engine runs autonomously: an unspecified choice is logged as an assumption, never a question
(see the sub-skill). **What it does ask comes in one message before the run:** the ticket; for a product or a system
that grows, the [setup questions](../software-engineer/system-design/SKILL.md#setup-questions), each with a
recommendation; and, for any other build with screens and no approved
[design system](../design/core/references/design-system.md), the design direction, colours and pictures. A product or a
growing system then gets the main architecture choices before its first build task, and its design direction after
those are approved. No answer possible means `assumed`, and the report says so at the top; that is a run told not to
wait, not a user who hasn't replied yet. When the user wants it to run unattended until it's done,
ask the first message, then start agent-kit [`persist`](../agent-kit/persist/SKILL.md) with `T close <slug>` as one of
its checks.

**A standing team on GitHub** is only for a project that wants its issues worked in a loop: then copy
[`templates/`](templates/) (`agents/`, `commands/`, `team.json`, `mcp.json`) into the repo's `.claude/` and follow
[`agent-kit team`](../agent-kit/team/SKILL.md). `CHANGE.md` stays here; the engine copies it into the plan's folder.

## Asking on a page

The questions above (ticket, setup, design direction, architecture choices) go on a page that opens in the browser and sends
the answers back to this session, so the person answers beside the pictures with clicks.

1. Mark each question in an HTML page, usually the design page in `work/plans/<slug>/report/`; for questions alone, write a
   small one there:

   ```html
   <section data-ask="database" data-options="SQLite, one file|PostgreSQL">
     <h3>Database</h3>
     <p>Easy to back up, enough for one business.</p>
   </section>
   ```

   The first option is your recommendation, and the page says so. Without `data-options` the person types the answer.
   The page numbers the questions and adds Previous, Next and a jump to the ones left, so don't count or number them in
   your own headings. Put each one where it shows without switching a tab or a view.
2. Run it in the background and give that command a time limit no shorter than the page's countdown (Claude Code:
   `timeout: 7200000`, 2 hours, its longest), or the agent's default limit can stop it before the person answers. Then
   end your turn or go on with work that doesn't depend on the answers:
   `uv run --script <plans>/scripts/review.py work/plans/<slug>/report/design.html`
   It prints the address first: pass it on if no page opened.
3. Read its output when it exits (also saved beside the page as `.answers.toon`; the next round deletes that file as it
   starts). `approved`: every question is answered, so record what was asked: `Decided by: user` on a setup row,
   `approved: user <date> <pick>` in `system.toon` for a design direction, and `Approved: user <date>` in
   `ARCHITECTURE.md` only when the page showed the architecture's own choices. Approving the setup questions is not
   architecture approval. `changes`: make them, then ask again. Exit 3 is no answer: never fill it in. Exit 2 naming a
   CSP `<meta>`, a `<base href>` or a `<template>`: take it out of the page, the answer fields can't work with it.

**Countdown and closing.** The page counts down 120 minutes and closes its tab once the answers are sent. At zero nothing
is approved or filled in, and a tab with nothing entered closes too. To change this, write `work/plans/review.toon` for
every plan, or `work/plans/<slug>/review.toon` for one (in Claude Code keep `minutes` at 120 or less):

```
minutes: 60
close: false
```

Can't keep a command running, or no browser on this machine: ask in chat, in one numbered message.

## Duplicated work and what a rework removes

For "is anything duplicated?", "what do we lose in the rework?" or "compare before and after", and before any rework that
merges or removes something. It needs no plan until the user picks rows to do.

1. **Check the claim in the code and on the running app.** Mark each row not seen on screen. When an agent already
   listed them, check its rows instead of searching again.
2. **One card per duplicate, and one per rework already done:** *today*, *after*, *gone*, *stays*. Put today's screenshot
   beside the after picture, on the project's local stack with made-up data. *Gone* names each control, field, screen or
   behaviour a person loses, or says `nothing`. A removed field also says what happens to the data already stored in it.
3. **Serve it locally** with [`review.py`](#asking-on-a-page), one `data-ask` per row with `Merge|Keep both`, and for a
   rework already done `Keep|Bring back`. Write the page in `work/plans/<slug>/report/`, or in `work/review/` without a
   plan. Never publish it as a claude.ai artifact or to any hosted page, even when another command or tool suggests it,
   unless the user asks for that.
4. **Nothing is removed without the user's answer.** This is an exception to running autonomously. Each approved removal
   becomes a task whose check names what is gone and what stays.

## Screens are designed, not only built

A test run that passes shows that a screen works, not that anyone designed it. So a plan with `new` or `rework` screens leaves the
[design core](../design/core/SKILL.md#build-from-a-short-prompt) steps' results in `work/plans/<slug>/design/`, and
`verify_design.py` turns them into the verdict `T close` reads:

1. **Before the first edit of a rework:** bench the old screens into `design/before/`, and list what people do there today as `KEEP`
   rows. A rework changes the look, not what people can do. `T close` refuses a rework without that bench.
2. **Before any code:** references, directions, the user's pick, `design/system.toon`. A plan that adds screens or sections
   writes their user flow to `work/plans/<slug>/design/flow.md` (the project's `design/flow.md` counts too). `T start` refuses a build task on new or reworked screens
   without an approved `system.toon`, and on new screens or sections without the flow. A product also needs `decisions.md`
   and `brand.md` beside `system.toon`, in the order of [product design](../design/core/references/product-design.md).
3. **After the build:** `glance.py`, then critics who saw only the pictures.
4. `uv run --script <design>/core/scripts/verify_design.py work/plans/<slug>/design --src <styles> [--rework] [--product]`, from the project root.
   A plan opened with `--from <poc>` closes only on a `--product` check.

The report says at the top when the user didn't pick the design, when only its author scored it, or when `--no-design "<why>"`
skipped the check or let the build start first. Say the same in the hand-over.

## From a poc to a product

**A poc that works is where the product starts, not where the work ends.** As soon as its answer is yes and the user wants to keep it, or
asks for one more thing on it, open the product plan and start system design without being asked. `T close` prints the command for a poc
with screens, and `T add` and `T system <slug> grows` refuse to grow any closed poc. In a `large` plan the same moment is right after task 1. `--from`
takes a closed `poc`, or a closed `large` plan that was built as a proof.

**PoC code is evidence, not the codebase.** Make a new, empty folder, and run there
`T init <slug> --title "<what>" --kind large --from <the poc's plan folder> --screens new --system grows --goal "<done means>"`. Carry over requirements, tests, fixtures,
measurements and lessons; never copy the folder and rework it. Then, in this order:

1. What the poc proved, written into the product's spec, plus what it left out on purpose: errors, empty lists, sign-in, real amounts of data.
2. The setup questions, in one message.
3. `ARCHITECTURE.md`, challenged by a second reader, then approved by the user.
4. Design system and user flow. The screens are designed again from ready-made parts.
5. The chosen stack's starter, then the parts: a walking skeleton first, then one at a time with flow-coder and qa.
6. Deploy with devops.

## Tracking

`track.py` keeps the tasks in `track.json` for agents and writes `REPORT.md` for people on every command.

```bash
T init  <slug> --title "<what>" --kind poc|large|change --screens none|same|new|rework --system same|grows --goal "<done means>"
T add   <slug> "<task>" --check "<how done is checked>" --after T1 --covers FR-2   # a finished plan: --system same|grows
T next  <slug>                              # what can start now
T start <slug> T2 --by "<agent>"             # --no-architecture / --no-design "<why>" record a skip
T finish <slug> T2 --proof "<what the check showed>"
T block | drop | reopen <slug> T2 --why "<reason>"
T note  <slug> "<decision>"
T screens <slug> rework --why "<reason>"    # the answer changed on the way
T system <slug> grows --why "<what>"         # update ARCHITECTURE.md after this
T close <slug>                              # exit 0 only when tasks, spec, test plan, architecture and verified results agree
```

- **One writer.** Only the main session runs the commands that change a plan. A worker gets its task's title, check and spec in the
  brief, and reports back.
- **`REPORT.md` is generated.** Never edit it; `T note` adds to it.
- **Write for the reader.** Task titles, proofs and reasons say what works, in plain words: "two buyers can't take the
  last item", not "updated lock.py".

## Rules every phase keeps

- **No build before the architecture**, when the system is new or grows. `track.py` refuses to start or close without a
  passing `ARCHITECTURE.md`, and fails a product file that is mostly PoC lines and isn't listed there.
- **No screen before an approved design system.** `design/system.toon` passes `system.py`, or says `approved: assumed` because
  nobody could answer, and then the report says the user hasn't picked it. `T start` holds build tasks until then. A small tool (`kind: tool`) needs 3 to 5 references and two directions, not the full board.
- **Cost is measured at real size.** On anything metered or capped, the spec has a running-cost requirement, tested with a year of
  data stored.
- **The spec is the source of truth.** Build to the spec and the test plan, not to a running guess.
- **Nothing hardcoded.** No code before `flow.md` exists. Every value that can differ has a source in the spec's data table, and one
  more item of any list needs a data change only. A small PoC gets a small `flow.md`, not none.
- **Reuse before building.** Each phase calls the skill that owns it; don't re-implement design, flow-coder, qa or devops here.
- **Cheap and fast is the default.** Any fan-out (the step-2.2 council, parallel workers) follows
  agent-kit `cost` + `prompt-cache`: the cheapest tier that finishes, a checkable finish line, a shared cached prefix.
- **A `--selftest` on anything stateful**, so a phase can prove itself without a full run.
- **No comments in code**, the [software-engineer rule](../software-engineer/SKILL.md#rules-every-sub-skill-keeps):
  names carry the meaning, the why goes in the commit or the PR. Every worker brief states it.
- **Nothing leaves the machine without a ticket or a yes.** No push, no issue, no PR in local tracking.
- **Not done until `T close` exits 0**, and no PR before that.

Background and the skills this pipeline is built on: [`references/best-practices.md`](references/best-practices.md).

## Check

`uv run --script scripts/track.py --selftest`, `uv run --script scripts/check_architecture.py --selftest` and
`uv run --script scripts/review.py --selftest`
