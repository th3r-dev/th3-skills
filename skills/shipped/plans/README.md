<p align="center"><img src="assets/hero.svg" width="100%" alt="plans: one request in, a tested result out. Sorts the request, writes the spec, splits it into tasks, checks the evidence with qa and reports in the project."></p>

# plans

Plan the work, then do it: one orchestrator over the other th3-skills. It takes an idea to prove, a large request, or a change to a shipped feature. Tasks and results are tracked in the project, with no GitHub setup; a ticket and a PR are there when you ask for them.

| Part | What it does |
|---|---|
| orchestrator ([SKILL.md](SKILL.md)) | Sorts the request, asks once whether you want a ticket (default: no), then routes it: a councilled spec, subtasks with the riskiest idea first, code through flow-coder, tests designed and their evidence checked with qa, and a report |
| [`scripts/track.py`](scripts/track.py) | Keeps the plan in `work/plans/<slug>/`: `track.json` for agents, `REPORT.md` for people. `close` passes only when every task is closed, every requirement has a task and a verified test, the results match the test plan, and new or reworked screens passed the design check. A closed poc with screens prints the design step that comes next, and can't be extended with `add` |
| [`templates/CHANGE.md`](templates/CHANGE.md) | The spec for changing a shipped feature: what it does today, what changes, what must not, who it touches, how to undo it |
| [`poc-spec-driven-builder`](poc-spec-driven-builder/SKILL.md) | The engine: research → spec → five-advisor council → tasks → test plan → build → checked evidence → report, and a PR when there is a ticket. Runs without pausing for clarification |
| [`templates/`](templates/) | For a standing team on GitHub, copied into a project's `.claude/`: a role-agent rule, a lead-loop command, a team board config and an MCP config stub |

The agent's instructions are in [SKILL.md](SKILL.md); the background is in [references/best-practices.md](references/best-practices.md).

```
npx skills@latest add th3r-dev/th3-skills --skill plans
```
