<p align="center"><img src="assets/hero.svg" width="100%" alt="plans: one request in, a tested result out. Sorts the request, writes the spec, splits it into tasks, checks the evidence with qa and reports in the project."></p>

# plans

Plan the work, then do it: one orchestrator over the other th3-skills. It takes an idea to prove, a large request, or a change to a shipped feature. A PoC that becomes a product, or a system that grows, is designed before it is built. Tasks and results are tracked in the project, with no GitHub setup; a ticket and a PR are there when you ask for them.

| Part | What it does |
|---|---|
| orchestrator ([SKILL.md](SKILL.md)) | Sorts the request, asks once whether you want a ticket (default: no), then routes it: a councilled spec, system design for a product or a growing system, subtasks with the riskiest idea first, code through flow-coder, tests designed and their evidence checked with qa, and a report. Its questions are answered by click on a page that sends them back to the session. Duplicated work and reworks are shown there as today, after, gone and stays, served locally, and nothing is removed without an answer |
| [`scripts/track.py`](scripts/track.py) | Keeps the plan in `work/plans/<slug>/`: `track.json` for agents, `REPORT.md` for people. `start` and `close` refuse a product from a poc, a system that grows or a large plan with new screens until its architecture passes, `start` also refuses new or reworked screens without an approved design system, and new screens without a user flow. `close` passes only when every task is closed, every requirement has a task and a verified test, the results match the test plan, and new or reworked screens passed the design check. A closed poc can't be grown, and a new request on any finished plan has to say whether the system grows |
| [`scripts/check_architecture.py`](scripts/check_architecture.py) | Checks a plan's `ARCHITECTURE.md`: approved, challenged, filled in, each requirement owned by a part, and a product that isn't the PoC's code copied over |
| [`scripts/review.py`](scripts/review.py) | Opens a report page in the browser with answer fields added to its questions, numbered, with Previous, Next and a jump to those left; counts down, waits, and prints the answers for the agent: approve, or ask for changes. `review.toon` sets the minutes and whether the tab closes itself |
| [`templates/CHANGE.md`](templates/CHANGE.md) | The spec for changing a shipped feature: what it does today, what changes, what must not, who it touches, how to undo it |
| [`templates/ARCHITECTURE.md`](templates/ARCHITECTURE.md) | The system design: setup answers, parts, data, interfaces, quality targets, deployment, decisions, what came over from the PoC |
| [`poc-spec-driven-builder`](poc-spec-driven-builder/SKILL.md) | The engine: research → spec → five-advisor council → system design → tasks → test plan → build → checked evidence → report, and a PR when there is a ticket. Asks only the ticket, design and setup choices |
| [`templates/`](templates/) (the rest) | For a standing team on GitHub, copied into a project's `.claude/`: a role-agent rule, a lead-loop command, a team board config and an MCP config stub |

The agent's instructions are in [SKILL.md](SKILL.md); the background is in [references/best-practices.md](references/best-practices.md).

```
npx skills@latest add th3r-dev/th3-skills --skill plans
```
