---
name: software-engineer-system-design
description: >-
  System design before product code: what the PoC proved, the setup questions asked in one message, ARCHITECTURE.md
  (parts, data, interfaces, quality targets, deployment, decisions) challenged by a second reader and approved, then
  the user flow, a walking skeleton and one part at a time. PoC code is evidence, not the codebase. Use WHENEVER the
  work is "turn the PoC into a product", "make it a real app", "system design", "design the architecture", "set up the
  project", "which stack", "walking skeleton", "add sign-in", "add roles", "add a database", "ออกแบบระบบ",
  "วางสถาปัตยกรรม", "ตั้งโปรเจกต์", "เอา PoC ไปทำจริง".
---

# software-engineer-system-design

Decide how it is built, show the choices, then build.

**When:** a PoC the user wants to keep; a large request with new screens; any request that adds a part, stored data,
sign-in or roles, deployment or new sections, however it was sorted. [`plans`](../../plans/SKILL.md) records this
(`--from`, `--system grows`) and `track.py` starts no build task until `ARCHITECTURE.md` passes; a large plan may
prove its riskiest idea first.

## PoC code is evidence, not the codebase

What carries over: requirements, tests, fixtures, measurements and lessons. The product starts in a new folder, from
the chosen stack's own starter. Never copy the PoC folder and rework it. A PoC file moves only when `ARCHITECTURE.md`
names the part it goes into, its tests come with it, and the reason is written.

## Steps, in order

1. **Read what the PoC proved:** its report, spec, test results and measurements. Put the product's requirements in
   the plan's spec, with what the PoC left out on purpose: errors, empty lists, sign-in, real amounts of data.
2. **Ask the setup questions** in one message or [on a page](../../plans/SKILL.md#asking-on-a-page), each with a
   recommended answer. Skip what the user already said. Then stop and wait. Only in a run told not to wait, take the
   recommendation and mark the row `assumed`.
3. **Write `ARCHITECTURE.md`** in the plan folder from
   [`templates/ARCHITECTURE.md`](../../plans/templates/ARCHITECTURE.md). Every requirement id belongs to a part. Each
   quality target has a number and the check that measures it. Each package or service added gets a Decisions row,
   checked as in [choosing the stack](references/stack.md): light, trusted, in any language.
4. **Have it challenged** by a reader who didn't write it: a fresh agent or session given only `ARCHITECTURE.md` and
   the spec, asked what breaks. Answer each objection under Challenge. No second reader possible: write
   `Challenged by: nobody, <why>`.
5. **Show the main choices** before the first build task, the same way: what you took, instead of what, and why.
   Record `Approved: user <date>, <what they picked>`, or `assumed, <why>` when nobody can answer. Their approval of the
   setup questions (step 2) is not this one.
6. **Design the screens**, when there are any: design system and user flow
   ([design core](../../design/core/SKILL.md#build-from-a-short-prompt),
   [product design](../../design/core/references/product-design.md)). New screens or sections need their
   `design/flow.md`, in the plan or in the project, before any code, server code included.
7. **Split into parts**, one task each. The first is the walking skeleton: starter, lint, test, CI, README, env
   example, and one thin slice through every layer, end to end.
8. **Build one part at a time** with [flow-coder](../flow-coder/SKILL.md) and [qa](../qa/SKILL.md), each tested before
   the next starts.
9. **Deploy** with [devops](../devops/SKILL.md).

## Setup questions

| Ask | Recommend |
|---|---|
| Platform and hosting, with the budget a month | the cheapest that meets the quality targets |
| Stack | what the user or team already runs, from its official starter; anything new passes [the stack checks](references/stack.md) |
| Data store | the simplest that holds a year of data and can be backed up |
| Users and sign-in: each kind of user (a person, a company), what differs for each, and the roles | ask, don't guess from the PoC; a maintained library or service for sign-in, never hand-written |
| UI languages | English and Thai, unless the user named one ([i18n](../i18n/SKILL.md)) |
| Repo and CI | a new repo, with CI running lint and tests on every push |
| What happens to the PoC | keep it read-only until the product passes its tests |

## Check

```bash
uv run --script <plans>/scripts/check_architecture.py work/plans/<slug> [--built]
```

[`check_architecture.py`](../../plans/scripts/check_architecture.py) fails on a missing approval or challenge, an
empty section, a setup row without `user` or `assumed`, a requirement no part owns, a target without a number, product
and PoC folders that contain each other, and a product source file that is mostly PoC lines and isn't listed as
ported. A ported file brings its tests, unless it is markup or a `*.config.*` file. `PoC code` and `Product code`
are read from the project root, and the files in the Code table from those two folders. Files in dot folders and
framework starter files (`*.config.*`, `*.d.ts`, `main.tsx`, `layout.tsx`, the starter stylesheets, Django's
`manage.py`, `settings.py`, `wsgi.py`, `asgi.py`) are not compared.

A product made with `--from` needs the PoC folder for that last check. Once it has passed with the folder there, the
tracker remembers it, and a machine without the folder gets a caution in the report instead of a failure.

The plan tracker, `T` = `uv run --script <plans>/scripts/track.py`, runs this check on `T start` and `T close`.
`--no-architecture "<why>"` records a skip, and the report says so at the top.

## Later requests

A request that changes the system updates `ARCHITECTURE.md` before any code. Record it first,
`T system <slug> grows --why "<what it adds>"`, then update the file, ask about what is new, and repeat steps 4 and 5.
When the plan was finished, or was `same` before, the tracker holds the build until the file has changed.
A new plan copies the last one in and updates it; `T start` refuses an unchanged copy.
