<p align="center"><img src="assets/hero.svg" width="100%" alt="software-engineer: build, test, ship and run it. Seven groups: devops, qa, containers, vulnerabilities, release docs, flow-coder, i18n."></p>

# software-engineer

Software engineering toolkit, one skill with eight groups of sub-skills under one rule set.

| Group | What it does |
|---|---|
| [`system-design`](system-design/SKILL.md) | For a PoC that becomes a product or a system that grows: a light, trusted stack picked from [listed sources](system-design/references/stack.md), setup questions, a challenged and approved `ARCHITECTURE.md`, a walking skeleton, then one part at a time |
| [`devops`](devops/README.md) | Infra changes on real machines in a fixed order with a before / steps / after / rollback report, what goes up in a release, the system diagram |
| [`qa`](qa/README.md) | Test evidence for web portals: Q&A answer review, export evidence, Excel-import test sets, the result on the Jira ticket |
| [`containers`](containers/README.md) | Container tool setup, images from a best-practices reference, a container security audit, Podman disk reclaim |
| [`dependency-vuln-explainer`](dependency-vuln-explainer/README.md) | Does a Dependabot alert or CVE reach the app, with the fix options ranked |
| [`release-docs`](release-docs/SKILL.md) | The release report for the PM, the BA and QA, checked by a script and rendered to PDF |
| [`flow-coder`](flow-coder/SKILL.md) | Flow first (Mermaid flowchart, data table, cases), then data-driven code and a hardcode scan; ships the `flow-coder` agent |
| [`i18n`](i18n/SKILL.md) | English and Thai from the first commit: which language a request gets, message catalogs, Thai dates and sorting, and a script that fails on a missing or mismatched message |

## Rules

Every group keeps the rules in [SKILL.md](SKILL.md#rules-every-sub-skill-keeps). The one a hook enforces:
**no comments in code**. [`scripts/no_comments.py`](scripts/no_comments.py) checks a file, the whole repo
(CI), or strips them with `--fix`. To enforce it in a Claude Code project, add a PostToolUse hook:

```json
{"matcher": "Write|Edit|Bash", "hooks": [{"type": "command",
  "command": "uv run --no-project python <path>/software-engineer/scripts/no_comments.py --hook"}]}
```

After a Bash command the hook checks only the lines that command added, so old comments in the file don't block it.

A repo whose own convention keeps some comments (a ticket key on a change, say) keeps them: pass
`--allow 'PROJ-\d+'` (repeatable) to `--hook`, CI and local runs, so only comments that match pass.
The repo's convention wins over this rule; if most of its comments are wanted, skip the hook there.

Other agents: run `uv run --no-project python <path>/software-engineer/scripts/no_comments.py` in CI or a pre-commit hook.

```
npx skills@latest add th3r-dev/th3-skills --skill software-engineer
```
