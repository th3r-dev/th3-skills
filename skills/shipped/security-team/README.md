# security-team

Blue-team security for the team's own systems: scope an assessment with the owner's sign-off, find
what an attacker could use, fix it through software-engineer, prove it with a qa retest, and add a
regression test and a detection rule. Runs only when the user calls it.

The agent's instructions are in [SKILL.md](SKILL.md).

| File | Covers |
|---|---|
| [harness/vdh/](harness/vdh/) | Vulnerability Discovery Harness: recon, hunt, validate, report against your own target (SQLite state, scope files) |
| [harness/vdh/scopes/own-system.example.json](harness/vdh/scopes/own-system.example.json) | The scope template: owner, sign-off, window, targets, exclusions |
| [references/evidence-report.md](references/evidence-report.md) | One confirmed finding to a fix ticket: evidence, severity, retest steps, the guard after the fix |
| [references/cloudflare-audit.md](references/cloudflare-audit.md) | Coverage-led audit from [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) |
| [references/multi-agent-hunt.md](references/multi-agent-hunt.md) | Parallel hunters per vuln class, an independent validator |
| [references/subagent-brief.md](references/subagent-brief.md) | Briefing a subagent: scope, forbidden actions, deliverables, finish line |
| [references/vuln-classes.md](references/vuln-classes.md) | Per-class playbook: tools, payloads, method |
| [references/artex.md](references/artex.md) | ARTEX setup, configuration, tasks, retest |
| [references/agentic-skills-top10.md](references/agentic-skills-top10.md) | OWASP Agentic Skills Top 10 and the pre-install checklist |
| [references/skillspector.md](references/skillspector.md) | NVIDIA SkillSpector, scanning a skill before install |
| [references/practice-targets.md](references/practice-targets.md) | Deliberately vulnerable labs for practice |
| [references/test-harness.md](references/test-harness.md) | Local DVWA / Juice Shop bench |

```bash
uv run skills/shipped/security-team/scripts/check_security.py selfcheck
```
