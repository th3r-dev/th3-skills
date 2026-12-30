---
name: plans
description: >-
  Plan the work, then do it: one orchestrator that takes a request from a plan to a tested result with a report
  anyone can read. Three kinds of request: (1) an idea to prove, a PoC; (2) a large request, where the riskiest idea
  is proven first and the rest is split into subtasks and worked one by one; (3) a change to a shipped feature, which
  starts from a change spec (what it does today, what changes, what must not). Tests are designed and their evidence
  checked with the qa skill. Asks once whether a ticket is wanted, and the default is no: tasks and results are then
  tracked in the project, in work/plans/<slug>/REPORT.md, with no GitHub setup. With a ticket it ends in a PR.
  Use WHENEVER the work is "plan this", "plan then build", "design then build", "break this down", "split into
  subtasks", "big feature", "change how X works", "change request", "write a spec for this change", "prove this works",
  "is this feasible", "build a PoC", "prototype", "spec-driven", "track the tasks", "continue the plan", "set up the
  team and build it", "วางแผนแล้วทำ", "แตกงานย่อย", "แก้ฟีเจอร์เดิม", "ทำ PoC", "พิสูจน์ว่าไอเดียนี้เวิร์ค".
  Read the sub-skill's SKILL.md before acting.
---

# plans: plan the work, then do it

One request in, a tested result and a readable report out. `plans` is the router; the step-by-step engine is
[`poc-spec-driven-builder/SKILL.md`](poc-spec-driven-builder/SKILL.md). Each phase hands off to the
th3-skill that already owns that job, so nothing here re-implements what another skill does.

## Before anything else

1. **Continue or start?** Run `T list`. A line that says `DESIGN NEXT` or `DESIGN NEVER CHECKED` comes before the request itself:
   tell the user and do the design step first. When a plan already covers the request, read its `REPORT.md` and carry on from
   `T next <slug>`; don't start a second one. `T` is `uv run --script <plans>/scripts/track.py`.
2. **Which kind?**

   | The request | Kind | What is different |
   |---|---|---|
   | an idea nobody has proven yet | `poc` | proves one thing, then stops |
   | several parts that could ship on their own, or too big for one sitting | `large` | the riskiest idea is task 1 and nothing else starts until it is proven; the rest is split into subtasks |
   | new behaviour for something users already have | `change` | starts from [`templates/CHANGE.md`](templates/CHANGE.md) instead of an SRS; what must not change gets its own tests |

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
| 1 · Clean the requirement | [`design`](../design/SKILL.md) when there are real screens or flows; the engine writes the SRS or the change spec, and a council pressure-tests it | 1–2.5 | `SRS.md` or `CHANGE.md`, the subtasks |
| 2 · Build and test | [`qa test-design`](../software-engineer/qa/test-design/SKILL.md) for the cases, [`flow-coder`](../software-engineer/flow-coder/SKILL.md) for all code, [`devops`](../software-engineer/devops/SKILL.md) for infra, [`qa evidence`](../software-engineer/qa/evidence/SKILL.md) for the proof | 3–4 | `TEST_PLAN.md`, `flow.md`, `qa/verify.md` saying PASS |
| 3 · Hand over | the engine closes the plan; with a ticket it also opens the PR | 5–6 | `REPORT.md`; the PR when there is a ticket |

The engine runs autonomously: an unspecified choice is logged as an assumption, never a question
(see the sub-skill). **Two questions may come before the run, together in one message:** the ticket, and, when the
build has screens and no approved [design system](../design/core/references/design-system.md), the design direction,
colours and pictures. When the user wants it to run unattended until it's done, ask those first, then start agent-kit
[`persist`](../agent-kit/persist/SKILL.md) with `T close <slug>` as one of its checks.

**A standing team on GitHub** is only for a project that wants its issues worked in a loop: then copy
[`templates/`](templates/) (`agents/`, `commands/`, `team.json`, `mcp.json`) into the repo's `.claude/` and follow
[`agent-kit team`](../agent-kit/team/SKILL.md). `CHANGE.md` stays here; the engine copies it into the plan's folder.

## Screens are designed, not only built

A test run that passes shows that a screen works, not that anyone designed it. So a plan with `new` or `rework` screens leaves the
[design core](../design/core/SKILL.md#build-from-a-short-prompt) steps' results in `work/plans/<slug>/design/`, and
`verify_design.py` turns them into the verdict `T close` reads:

1. **Before the first edit of a rework:** bench the old screens into `design/before/`, and list what people do there today as `KEEP`
   rows. A rework changes the look, not what people can do.
2. **Before any code:** references, directions, the user's pick, `design/system.toon`. A product also needs `decisions.md`, `flow.md`
   and `brand.md` beside it, in the order of [product design](../design/core/references/product-design.md).
3. **After the build:** `glance.py`, then critics who saw only the pictures.
4. `uv run --script <design>/core/scripts/verify_design.py work/plans/<slug>/design --src <styles> [--rework] [--product]`, from the project root.
   A plan opened with `--from <poc>` closes only on a `--product` check.

The report says at the top when the user didn't pick the design, when only its author scored it, or when `--no-design "<why>"`
skipped the check. Say the same in the hand-over.

**A poc that works is where design starts, not where the work ends.** As soon as its answer is yes and the user wants to keep it, or
asks for one more thing on its screens, open the product plan and load the design skill without being asked. `T close` prints the
command, and `T add` refuses to grow a closed poc that has screens. In a `large` plan the same moment is right after task 1.

**From a poc to a product:** open a new plan with `T init <slug> --kind large --from <poc-slug> --screens new`. Carry over what the poc
proved: its requirements, their tests, the core logic and what it learned. Its screens were made to answer a question, so design
them again from ready-made parts; don't restyle them. Then add what the poc left out on purpose: errors, empty lists, sign-in, real amounts of data.

## Tracking

`track.py` keeps the tasks in `track.json` for agents and writes `REPORT.md` for people on every command.

```bash
T init  <slug> --title "<what>" --kind poc|large|change --screens none|same|new|rework --goal "<done means>"
T add   <slug> "<task>" --check "<how done is checked>" --after T1 --covers FR-2
T next  <slug>                              # what can start now
T start <slug> T2 --by "<agent>"
T finish <slug> T2 --proof "<what the check showed>"
T block | drop | reopen <slug> T2 --why "<reason>"
T note  <slug> "<decision>"
T screens <slug> rework --why "<reason>"    # the answer changed on the way
T close <slug>                              # exit 0 only when tasks, spec, test plan and verified results agree
```

- **One writer.** Only the main session runs the commands that change a plan. A worker gets its task's title, check and spec in the
  brief, and reports back.
- **`REPORT.md` is generated.** Never edit it; `T note` adds to it.
- **Write for the reader.** Task titles, proofs and reasons say what works, in plain words: "two buyers can't take the
  last item", not "updated lock.py".

## Rules every phase keeps

- **No screen before an approved design system.** `design/system.toon` passes `system.py`, or says `approved: assumed` because
  nobody could answer, and then the report says the user hasn't picked it. A small tool (`kind: tool`) needs 3 to 5 references and two directions, not the full board.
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

`uv run --script scripts/track.py --selftest`
