---
name: software-engineer-flow-coder
description: >-
  Flow first, then code: draw the runtime flow of a feature or script (inputs, steps, decisions, error
  paths, the data each step reads) as a Mermaid flowchart in flow.md, then write code that follows it
  and is driven by data instead of hardcoded values (config, input, discovery, dispatch tables, dynamic
  programming where subproblems overlap), with one test per branch of the flow and a hardcode scan.
  Use WHENEVER the work is "design the flow then write the code", "flow first", "ออกแบบ flow ก่อนเขียนโค้ด",
  "no hardcode", "ไม่ hardcode", "make it dynamic", "data-driven", "config-driven", "dynamic programming",
  or the flow-coder agent is started.
---

# software-engineer-flow-coder

Two phases, in order. No code is written before `flow.md` exists, and the code may not do anything the
flow doesn't show.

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

When the brief says `stop-after: flow`, stop here and hand `flow.md` back for approval.

## Phase 2: the code

Build exactly the flowchart. Rules on top of the [group rules](../SKILL.md#rules-every-sub-skill-keeps):

- **Read, don't assume.** Paths come from arguments or are found (`glob`, `Path.cwd()`), columns from the
  header row, enum values from the schema or the API, hosts from the inventory. Never a literal IP, URL,
  absolute path, email, ID or secret in code.
- **Tables over branches.** When cases differ only by data, put the cases in one mapping or one spec list and
  run one loop or one dispatch over it (`HANDLERS[kind](row)`), instead of an `if/elif` per case. A new case
  is then a new row, not new code.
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
A literal that really belongs in code (a public API's fixed base URL, say) is passed with `--allow <regex>`
and listed in `flow.md`'s data table as a constant, so the reason is written down.

Done when every Cases line has a passing test, the scan exits 0, and the code's branches match the flowchart's.

## The agent

[`agents/flow-coder.md`](agents/flow-coder.md) runs these three phases as a Claude Code subagent. The plugin
ships it (`th3-skills:flow-coder`); outside the plugin, copy it to `.claude/agents/`. Other agents (Codex,
Cursor, Gemini) read this file from `AGENTS.md`, `.cursor/rules` or `GEMINI.md` and follow the same phases.
