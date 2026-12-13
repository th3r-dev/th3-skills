---
name: security-team
description: >-
  Blue-team security for the team's own systems: scope a signed-off assessment of your own app,
  API or infra, find what an attacker could use (VDH harness, ARTEX, coverage-led audit, vuln-class
  playbooks, parallel hunters with an independent validator), turn each confirmed finding into a fix
  ticket for software-engineer, prove the fix with a qa retest, then add a regression test and a
  detection rule so the same attack is caught next time. Also audits agent skills before install.
  Runs ONLY when the user calls it ("/security-team", "run the security team", "blue team this",
  "security assessment of our system", "pentest our staging", "ตรวจความปลอดภัยระบบเรา",
  "ทีม security"); never route here on your own. Not for third-party targets or bug bounty.
disable-model-invocation: true
---

# security-team

The team attacks its own systems to defend them. Every finding ends as a fix, a retest and a guard;
a finding that only ends as a report is unfinished.

## When it runs

Only when the user calls it. Another skill may say in one line that a security pass would help; it
never starts one. Targets are systems the team owns with the owner's written sign-off, or the
deliberately vulnerable labs in [`references/practice-targets.md`](references/practice-targets.md).
Someone else's system, a bug bounty or a VDP is out of scope: say so and stop.

## The loop

| Step | Do | Read | Hands off to |
|---|---|---|---|
| 1 · Scope | copy [`own-system.example.json`](harness/vdh/scopes/own-system.example.json), fill owner, sign-off, window, targets, exclusions; staging first | this file's safety rules | the owner approves the scope file |
| 2 · Assess | small target: [`harness/vdh/`](harness/vdh/) `run --scope <name>`; broad surface: [ARTEX](references/artex.md); "did we really look": the coverage ledger in [`cloudflare-audit.md`](references/cloudflare-audit.md); per class: [`vuln-classes.md`](references/vuln-classes.md); fan-out: [`multi-agent-hunt.md`](references/multi-agent-hunt.md) with briefs from [`subagent-brief.md`](references/subagent-brief.md) | | |
| 3 · Confirm | reproduce twice, raw request/response plus a negative control, severity as fix priority | [`evidence-report.md`](references/evidence-report.md) | a fix ticket per finding |
| 4 · Fix | code: flow first, a data-driven fix; infra: the change order with rollback; images: the container audit; a dependency: reachability first | [`software-engineer`](../software-engineer/SKILL.md): [`flow-coder`](../software-engineer/flow-coder/SKILL.md), [`devops`](../software-engineer/devops/SKILL.md), [`containers`](../software-engineer/containers/SKILL.md), [`dependency-vuln-explainer`](../software-engineer/dependency-vuln-explainer/SKILL.md) | a PR |
| 5 · Retest | re-run the same request on the fixed build; ARTEX's retester for ARTEX findings | [`qa`](../software-engineer/qa/SKILL.md): [`ticket-report`](../software-engineer/qa/ticket-report/SKILL.md) posts the evidence | the ticket: fixed / still reproducible |
| 6 · Guard | a regression test that fails on the old build; a log or alert rule that fires on the attack; hardening the class (headers, input validation, least privilege) | [`evidence-report.md`](references/evidence-report.md) "after the fix" | the PR and the runbook |

Independent findings move through steps 3-6 in parallel (agent-kit `cost`: never idle while one waits).
The finder of a finding never validates it.

## Agent skills are attack surface too

Before installing a third-party skill or MCP server, run the checks in
[`agentic-skills-top10.md`](references/agentic-skills-top10.md) and [`skillspector.md`](references/skillspector.md).
A clean scan is a filter result, not a safety proof.

## Safety rules

- **Own systems, signed scope.** No test before the scope file names the owner and their approval.
- **Staging first.** Production only after the owner sees the risk and says "yes, production".
- **No destructive payloads.** Detection over exploitation; when impact needs proof, the minimum payload
  (a marker, a sentinel), then clean up.
- **Evidence over claims.** A scanner flag without manual confirmation is "unverified".
- **Secrets and real targets stay out of git.** Real scope files, keys and IPs live in env vars or
  gitignored files; only `*.example.json` is committed.
- **Draft, show, then act.** The owner sees the plan before step 2 and the findings before anything leaves the team.

## Tests

```bash
uv run skills/shipped/security-team/scripts/check_security.py selfcheck
uv run skills/shipped/security-team/harness/vdh/vdh.py selftest
uv run skills/shipped/security-team/scripts/bench_security.py selftest
```

Live bench against DVWA / Juice Shop with ARTEX: [`references/test-harness.md`](references/test-harness.md).

## Reply to the user

Lead with the scope status or the finding count, then the findings ranked by fix priority, the ticket
for each, and which are retested and guarded.

## Other agents

`disable-model-invocation` is Claude Code's switch for "only when called". Codex, Cursor and Gemini
ignore it: load this file only on request (not from `AGENTS.md`, `.cursor/rules` or `GEMINI.md`).
