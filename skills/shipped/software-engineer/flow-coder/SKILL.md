---
name: software-engineer-flow-coder
description: >-
  Flow first, then code: draw the runtime flow of a feature or script (inputs, steps, decisions, error
  paths, the data each step reads) as a Mermaid flowchart in flow.md, then write code that follows it
  and is driven by data instead of hardcoded values (config, input, discovery, dispatch tables, dynamic
  programming where subproblems overlap), with one test per branch of the flow, a case checklist that
  catches what branches miss (empty, many, the second and Nth time, after reload, error then retry), a run
  of every case on the real app, and a hardcode scan. Use WHENEVER the work is writing or changing a
  feature, endpoint, screen or script ("implement", "add a feature", "build the page", "fix this feature",
  "ทำฟีเจอร์", "เพิ่มฟีเจอร์", "แก้ฟีเจอร์"), "design the flow then write the code", "flow first",
  "ออกแบบ flow ก่อนเขียนโค้ด", "no hardcode", "ไม่ hardcode", "make it dynamic", "data-driven",
  "config-driven", "dynamic programming", or the flow-coder agent is started. Runs alongside a repo's own
  git-flow or ticket skill, not instead of it.
---

# software-engineer-flow-coder

Three phases, in order. No code is written before `flow.md` exists, the code may not do anything the
flow doesn't show, and nothing is called done until every case has run on the real app.

**The repo's own rules win.** In someone else's tree, its `CLAUDE.md`, `AGENTS.md` and its own skills
(a git flow, a ticket workflow) come first where they conflict with this file: if the repo keeps Thai
comments, keep them and skip `no_comments.py`. Say in the report which of this file's rules you dropped
and why. The flow, the cases and the proof are never dropped: a repo skill that covers the git side does
not cover them, so run these phases inside it.

**A change to the system starts in [system design](../system-design/SKILL.md)**: a new part, stored data, sign-in or
roles, deployment or new sections, or a PoC that has to become a product. `ARCHITECTURE.md` is updated and approved
first, then the code goes into the part that owns the requirement. PoC code enters a product only when
`ARCHITECTURE.md` lists the file.

**A change to how a screen looks starts in [`design`](../../design/core/SKILL.md#build-from-a-short-prompt)**, before Phase 1: a new
page, a new layout, a restyle, a new component. Its pick and its `design/system.toon` are inputs to the flow. One more field or
button made from the components the screen already has is code, not design: carry on here.

## Phase 1: the flow (`flow.md`)

Read the task and every file the change touches first. Then write `flow.md` next to the code (or in
`work/<task>/` when the code lives in someone else's tree) with three parts:

1. **Flowchart**: a Mermaid `flowchart TD` of the runtime path. Inputs at the top, outputs at the
   bottom, every decision a diamond with both branches drawn, every error path ending in a named
   outcome (exit code, message, retry). Mermaid renders on GitHub and in most editors, so no export step.
   A diagram of servers and networks instead of code paths belongs to [`devops-system-diagram`](../devops/system-diagram/SKILL.md).
   Code that loops on what it sees (a bot, a UI or screen driver, a poller) gets a `stateDiagram-v2`
   instead: one state per screen or mode, each arrow labelled with the cue that moves it, and a way out
   of every state (timeout, close, retry). Most fix-after-fix history in such code is a state nobody drew.
2. **Data table**: every value the code depends on, and where it comes from at run time.

   | Value | Source | Default |
   |---|---|---|
   | target hosts | `--inventory hosts.ini` | none, required |
   | column order | the sheet's header row | none, read every run |
   | retry count | `--retries` / `RETRIES` env | 3 |

   A value is **data** if it can differ between runs, machines, clients or releases: it gets a source.
   A value that cannot (a protocol constant, a unit conversion) stays a named constant in code.
   Tuned numbers (colour ranges, sizes, delays, confidence cut-offs) are data too: they live in one
   defaults table the code reads, overridable by a file such as `tune.json`, each with the sample it was
   tuned on.
3. **Cases**: one line per branch of the flowchart, written as input → expected result. These become the
   tests. When the input is live (a screen, a socket, a device), record samples once and replay them in the
   tests, so a case runs without the live source.

   Branches miss the bugs a user finds first: the list shows five items but *add* only works once. So
   for every action (add, edit, delete, submit, import, export) and every list, also write the rows of
   this checklist that apply, or a line saying why one can't happen:

   | Case | Catches |
   |---|---|
   | none, one, many items (past one page if it pages) | empty state, `[0]` instead of a loop, a missing paginator |
   | the same action a second time, and on the Nth item | state not reset, form not cleared, a duplicate key or ID, a handler bound once |
   | after a reload or refetch | a change kept only in client state, a cache that isn't invalidated |
   | invalid input, then a valid retry | an error state that blocks the next try |
   | a double click or a resubmit | duplicate rows, a race |
   | each role or permission that sees it | a button shown to a role the API rejects, or the reverse |
   | each language the product has, and a switch midway | leftover text, a lost form, a Buddhist year read as Christian ([`i18n`](../i18n/SKILL.md)) |
   | what is shown matches what is stored | a count, total or status computed in the UI that differs from the DB |

   Number the cases (`C1`, `C2`, …). The same numbers go on the tests and on the evidence.

When the brief says `stop-after: flow`, stop here and hand `flow.md` back for approval.

## Phase 2: the code

Build exactly the flowchart. Rules on top of the [group rules](../SKILL.md#rules-every-sub-skill-keeps):

- **Read, don't assume.** Paths come from arguments or are found (`glob`, `Path.cwd()`), columns from the
  header row, enum values from the schema or the API, hosts from the inventory. Never a literal IP, URL,
  absolute path, email, ID or secret in code.
- **A test can find every element.** A screen puts the ids from `design/elements.toon` on the real elements, as
  plain strings; no map yet means writing one first
  ([testable elements](../qa/test-design/references/testable-elements.md)), then `elements.py` passes on the map and the code.
- **Tables over branches.** When cases differ only by data, put the cases in one mapping or one spec list and
  run one loop or one dispatch over it (`HANDLERS[kind](row)`), instead of an `if/elif` per case. A new case
  is then a new row, not new code.
- **One more item is a data change.** For every list the feature has (maps, clients, file types, roles), add one
  more item as a case: if code has to change, that list is still hardcoded.
- **Dynamic programming where subproblems overlap.** Optimal order, minimum cost, counting paths, splitting
  or packing problems: write the recurrence in `flow.md` first, then `functools.cache` on the recursive form
  or a bottom-up table. Never enumerate every combination when a recurrence exists.
- **Defaults are overridable.** Every default in the data table has a flag or env var that changes it.
- **Not more general than the data table.** No config for a value the table calls a constant, no plugin
  system for one case.
- Give the script `--dry-run` if it changes state and `--selftest` if it has logic.

## Phase 3: proof

```bash
F=skills/shipped/software-engineer/flow-coder
uv run --no-project python -m pytest -q <tests>                       # one test per line in Cases
uv run --no-project python $F/scripts/hardcode_scan.py <changed files>  # or --diff dev
uv run --no-project python skills/shipped/software-engineer/scripts/no_comments.py
```

`hardcode_scan.py` reports IPs, URLs, absolute home paths, emails, inline secrets and threshold literals
(`> 150`, `< 0.25`; 0, 1, 2 and 0.5 pass) and exits 1 on any. Test and spec files skip the threshold rule
(`assert r.status_code == 302` is the expected value); secrets, URLs and IPs in them are still reported. On existing code, scan with `--diff` so only
the lines you added count.
The scan can't see a branch per item, a color table or a typed-in limit, so exit 0 is not proof on its own: read the
changed code against the data table too.
A literal that really belongs in code (a public API's fixed base URL, say) is passed with `--allow <regex>`
and listed in `flow.md`'s data table as a constant, so the reason is written down.

Unit tests prove the logic, not the feature. Then run every case on the real app, local or a dev
stack, never production without approval: drive the UI with Playwright or the browser tool, or call the
API with `curl`, and read the database back where the case says *stored*. Keep one line of evidence per
case in `flow.md` (`C3 · added a 2nd item · list shows 6, DB has 6 · screenshot c3.png`), so the
reviewer sees each case worked instead of clicking through it again. A case that can't run locally
(it needs a real device or a third party) is marked `not run` with the reason, never `pass`.

Done when every case has a passing test and a real-app result, the scan exits 0, and the code's
branches match the flowchart's. Run all of it **before** opening or updating a PR and paste each
command's result into the PR's evidence section; a PR opened first and checked after is not done.

## The agent

[`agents/flow-coder.md`](agents/flow-coder.md) runs these three phases as a Claude Code subagent. The plugin
ships it (`th3-skills:flow-coder`); outside the plugin, copy it to `.claude/agents/`. Other agents (Codex,
Cursor, Gemini) read this file from `AGENTS.md`, `.cursor/rules` or `GEMINI.md` and follow the same phases.
