---
name: artex
description: >-
  ARTEX operator guide and prompt writer: check or start an ARTEX instance, turn a security
  request into an ARTEX task goal and fields (scope, LLM chain, target gate, Turbo, budgets,
  task mode), use its pages and API, read findings and evidence (severity, triage status,
  verification, POE 0-4, retest), and word red-team and blue-team output (kill chain, ATT&CK,
  detection rules). Use only when the user calls it ("/artex", "use ARTEX", "write an ARTEX
  goal", "ARTEX task", "ARTEX finding", "red team this in ARTEX", "blue team this with ARTEX");
  never auto-load. For the team's own systems with written sign-off only, or the local practice
  labs; never a third-party target.
disable-model-invocation: true
---

# ARTEX operator

ARTEX is an autonomous penetration-testing platform: a planner splits a goal into intents,
workers run real tools, and results land in two linked graphs (shared asset graph + per-task
exploration graph) and in findings that carry the captured request/response as proof.
This skill is the manual door to it: prompting, setup, guardrails, findings, API, and the
red-team / blue-team wording.

## When it runs

Only when the user calls it. Another skill may mention ARTEX in one line; it never starts this.
Nothing here decides whether a target is legal: apply the safety gate first.

## Safety gate (before any command)

- **Own systems with written sign-off, or the local practice labs** in
  [`security-team/references/practice-targets.md`](../../shipped/security-team/references/practice-targets.md).
  A public IP or domain the user does not own is a third-party target: stop, say so, and offer a
  lab or a signed-scope target instead.
- **Staging first.** Production only after the owner says "yes, production" in writing.
- **Minimum-impact proof.** A marker or sentinel, never real data exfiltration, never destructive payloads.
- **Turn Turbo OFF** for any assessment you care about (Turbo defaults ON in the UI and API when omitted).
- **Secrets and real scope stay out of git and prompts.** Use env vars or gitignored files.

## Pick the job

| User asks | Read | Do |
|---|---|---|
| "start / install ARTEX", "ARTEX is down" | [`references/install.md`](references/install.md) | check `/api/health`, then the startup commands and env table |
| "write me an ARTEX goal / task prompt" | [`references/prompting.md`](references/prompting.md) | goal formula, task field cheat sheet, per-class templates |
| "set up guardrails / scope / approvals before running" | [`references/guardrails.md`](references/guardrails.md) | intercept rules, target gate, Turbo, budgets, noise, sandbox |
| "what does this page/tab show" | [`references/ui-map.md`](references/ui-map.md) | sidebar groups, task detail tabs, which page answers what |
| "use the API / curl" | [`references/api.md`](references/api.md) | auth, create task, LLM chain, findings, traffic, logs |
| "is this finding real / verified / what is POE" | [`references/findings.md`](references/findings.md) | severity, status, report_state, verification_status, POE 0-4, retest |
| "red team wording / ATT&CK / how to phrase an exploit finding" | [`references/red-team.md`](references/red-team.md) | RoE, kill chain, TTPs, finding and goal wording |
| "blue team wording / detection rule / triage / IR" | [`references/blue-team.md`](references/blue-team.md) | detection templates, IOC/IOA/TTP, triage, IR lifecycle, ARTEX controls |
| "benchmark the skill on a lab" | [`references/bench.md`](references/bench.md) | local DVWA / Juice Shop bench; never a third-party host |

## The model in one screen

1. **Task** = one engagement. It has a `goal` (the proof condition), companies (scope), LLM
   profiles (optionally rotating), budgets, and safety switches.
2. **Planner** reads the exploration graph and dispatches **intents**. A **worker** claims one
   intent, runs tools (Bash, HTTP, browser, MCP), and writes back **facts**, assets and **findings**.
3. **Asset graph** (`root_domain → subdomain → ip → service → app → endpoint`) is shared and
   company-scoped. **Exploration graph** (`goal → intent → fact → finding`) is per task. **Anchors**
   link them; coverage comes from that link.
4. `prove_goal` closes a goal; the last met goal completes the task. `goal_met` is unbound by
   default because it skips per-goal proof.
5. A finding is `verified` only with POE ≥ 3 plus verbatim `evidence_quotes` from a bound
   request/response. A retest verdict alone is not proof.

## The task prompt formula

```
Prove whether <attacker model> can <impact> on <target asset>.
Success = <the specific request/response or record> captured and recorded as one finding
          with exact evidence quotes (POE 3+).
Constraints: <scope and exclusions, minimum-impact, stop conditions>.
Stop when proven or the scope is exhausted.
```

Bad: "find all vulnerabilities on staging.example.com". Good examples and per-class templates are
in [`references/prompting.md`](references/prompting.md).

## Before creating a task (checklist)

1. Scope file or company scope names the owner and the approval; test staging first.
2. `target_gate`: leave `auto`/`on` for scoped tasks; never `off` unless the owner asked.
3. `turbo: false` (or leave Turbo off in the UI). Confirm with the owner if they want it on.
4. ARTEX's `[built-in]` deny rules (recursive deletes, disk wipes, `DROP`) left enabled, your own
   for the rest (e.g. `sqlmap --os-shell`), and a budget cap; noise profile `quiet`/`balanced`
   unless the owner approves more.
5. Task mode: `goal` for a proof question, `coverage` (profile `web_api`, `auth_access`,
   `recon_surface`) to exhaust the surface.
6. Watch the run: Sessions, Graph, Coverage graph, Approvals; read Findings and Traffic after.

## Reply to the user

Lead with the outcome (what was asked, whether it is allowed, what the goal/fields are), then the
exact prompt or command, then the guardrail or budget caveat. Never paste real scope files, keys
or target IPs into committed files.

## Check

```bash
uv run --no-project python skills/in-progress/artex/scripts/check_artex.py selfcheck
```

## Other agents

`disable-model-invocation` is Claude Code's switch for "only when called". Codex, Cursor and Gemini
ignore it: load this file only on request (not from `AGENTS.md`, `.cursor/rules` or `GEMINI.md`).
