---
name: th3-skills
description: >-
  The front door to the th3-skills toolkit: read what the user is actually trying to do and route it
  to the one skill that owns it, instead of guessing or hand-rolling. This is the default way to start
  any job in a project that has th3-skills installed. Use WHENEVER a request opens new work and the
  right skill isn't already obvious — "let's build this", "where do I start", "set up the workflow",
  "run the th3 workflow", "/th3-skills:th3-skills", "help me ship this", "วางแผนงาน", "เริ่มงานนี้ยังไง", "ใช้ th3-skills" —
  or any task that plausibly belongs to one of the toolkit's skills (plan/build, design, test, infra,
  games, marketing, docs, agents, dependencies, containers, cross-agent). Routes; it does
  not do the work itself — it hands off to the owning skill, defaulting to plans for anything that gets
  built. Read the chosen skill's SKILL.md before acting.
---

# th3-skills: the front door

One command for "I have a job, which skill does it?". Read the request, pick the row below, open that
skill's SKILL.md, and work from there. When a job spans phases — plan, design, test, ship — start at
[`plans`](../plans/SKILL.md); it already chains the others.

## Step 0: onboard (first call in a project)

Before routing, run from this skill's directory:

```bash
uv run --no-project python scripts/onboard.py
```

- On the first call in a project it checks the tools every th3 skill relies on (`uv`, `git`; `gh` and a git repo recommended) and saves the result per machine under `~/.cache/th3-skills/onboarded/`, never in the repo. Later calls print the saved state and go straight to routing.
- Exit 1 means a required tool is missing: show the user the install hint it printed and stop. If `uv` itself isn't found, give the install link from the script's `REQUIRED` table: <https://docs.astral.sh/uv/getting-started/installation/>.
- A `missing` recommended item is a warning. Mention it once, then route.
- `--force` re-checks after the user installs something. `--dry-run` checks without saving.

| When the work is… | Route to |
|---|---|
| Plan then build: an idea to prove, a large request to split into subtasks, a change to a shipped feature that needs a spec, "track the tasks" (the default for anything that ships) | [`plans`](../plans/SKILL.md) |
| Write or change code inside an existing project: flow first, data-driven, no hardcoded values, no comments | [`flow-coder`](../software-engineer/flow-coder/SKILL.md) |
| A PoC to turn into a product ("make it a real product"), system design or architecture, project setup, a change that adds a part, stored data or sign-in | [`plans`](../plans/SKILL.md), starting with [`system-design`](../software-engineer/system-design/SKILL.md) |
| A screen, page, component, flow, UI copy, a banner, a look to learn from ("like Linear"); a brand or rebrand, a cover or landing page; making an existing UI look or work better ("rework the UI", "ปรับ UI", "ทำให้สวยขึ้น") | [`design`](../design/SKILL.md) |
| Test evidence, a QA report, test-case design for an import, a pre-meeting answer review | [`qa`](../software-engineer/qa/SKILL.md) |
| ssh / infra change, a root cause, what's in a release, a system or network diagram | [`devops`](../software-engineer/devops/SKILL.md) |
| A game — idea to playable, Roblox, VFX, engine MCP, game UI, 3D models, its thumbnail or key art | moved to [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio): use its `/game-dev` skill and commands there; nothing in th3-skills builds games |
| Pricing, a marketplace listing, a blog post or its cover | [`marketing`](../marketing/SKILL.md) |
| Document or report something, a house-style PDF/DOCX, PDF page ops | [`documentation`](../documentation/SKILL.md) |
| The release report for the PM / BA / QA | [`software-engineer`](../software-engineer/SKILL.md) |
| Spawning agents, picking a model, prompt caching, an agent team, project RAG, persistent mode ("don't ask me, keep going until it's done") | [`agent-kit`](../agent-kit/SKILL.md) |
| A Dependabot alert, a CVE/GHSA, "does this vuln reach us" | [`dependency-vuln-explainer`](../software-engineer/dependency-vuln-explainer/SKILL.md) |
| Containers: install the tools, build an image the right way, a container security audit, Podman disk too big | [`containers`](../software-engineer/containers/SKILL.md) |
| Blue-team security on your own systems: a signed-off assessment, hardening, "what could an attacker use", auditing a skill before install | [`security-team`](../security-team/SKILL.md), user-invoked only: don't open it, tell the user to run `/th3-skills:security-team` |
| Which word to use: a technical term in Thai or English, a stiff translation | [tubsub](https://github.com/th3r-dev/tubsub), a separate repo |
| Fake-but-realistic Thai test data | [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub), a separate repo |
| "Rewrite my prompt", a prompt for Codex / Cursor / an image AI, a request too vague to route | [`prompt-brief`](../global-rules/prompt-brief/SKILL.md) |
| A shorter or sorted report, a summary of the work, a Thai version of one | [`report-style`](../global-rules/report-style/SKILL.md) |
| Making a skill or project work on Codex / Cursor / Gemini, handing off between agents | [`agent-kit/cross-agent`](../agent-kit/cross-agent/SKILL.md) |

## How to route

1. **Name the job in one line.** What outcome does the user actually want?
2. **Match the clearest row.** If two fit, pick the one that owns the *end* artifact (a tested build → `plans`, even if it also needs design). A poc that works and now has to be a real product → a new `plans` plan opened with `--from`, in a new folder: system design first, then `design` for its screens. Its code isn't built on or copied.
3. **Default to `plans`** whenever something is getting built or proven and no single row is obviously it — `plans` writes the spec, splits it into tasks, builds, has `qa` check the evidence, and reports in the project. It opens a ticket and a PR only when the user wants them.
4. **Open that skill's SKILL.md and follow it.** This front door only routes; the owning skill does the work.
5. If nothing fits, say so and proceed without a skill — don't force one.

Whatever the route, reports follow [`global-rules`](../global-rules/SKILL.md) (result first, short, sorted, English unless
the user asks for Thai), and code follows the software-engineer rules: no comments, Python through uv.

## Rules every route keeps

- **Work that goes to someone else says what the work does, not how it was made.** A report, a
  workbook, a ticket comment, a caption, a summary or a PR for a PM, BA, QA, owner or customer
  describes the result in the reader's words: what changed, what the screen shows, what is still open.
  Leave out the run's own detail:
  - **environment wiring:** "เชื่อมต่อ database nonprod", "ทำงานบน Mac", the lab, a tunnel, a port, a VPN
  - **code detail:** file paths, function and variable names, table and column names, internal row ids, commit hashes
  - **access:** login names, URLs, hosts, keys and passwords

  Name the environment and build once, where the reader needs it (a header line: "ทดสอบบน Non-Prod
  v1.2.22.1a-1"), never in every line.
- **The detail still exists; it goes where its reader is.** A developer report, an ops runbook, a
  before/after/rollback change report and a `HANDOFF.md` for the next agent keep the hosts, commands
  and paths, because their reader runs or changes the thing. When one piece of work feeds both kinds
  of reader, write the reader-facing text separately; don't trim the working notes down into it.
