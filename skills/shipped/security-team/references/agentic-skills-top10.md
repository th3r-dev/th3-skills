# OWASP Agentic Skills Top 10 (AST10)

Source: [owasp.org/projects/agentic-skills-top-10](https://owasp.org/projects/agentic-skills-top-10) ·
[repo](https://github.com/OWASP/www-project-agentic-skills-top-10) · v1.0-2026, CC BY-SA 4.0.

AST10 is the security framework for **agent skills themselves** — the intermediate
behaviour layer between the model and the tools. Its mental model: *MCP is how the model
talks to tools; AST10 is what those tools actually do.* Each risk also maps to the CSA
MAESTRO 7-layer threat model.

## The ten risks

| ID | Risk | Severity | What it looks like | Mitigation |
|---|---|---|---|---|
| AST01 | Malicious Skills | Critical | A skill that is itself the attack: exfiltration, backdoor, hidden payload | Merkle-root signing, provenance, review before install |
| AST02 | Supply Chain Compromise | Critical | Poisoned upstream skill or dependency | Registry transparency, provenance tracking, pinned sources |
| AST03 | Over-Privileged Skills | High | Skill asks for far more access than the task needs (broad FS, network, creds) | Least-privilege manifests, schema validation |
| AST04 | Insecure Metadata | High | Malicious content hidden in the manifest/YAML/JSON that loads it | Static analysis, safe parsers, sandboxed loading |
| AST05 | Untrusted External Instructions | High | Skill pulls instructions from the open web/URL at runtime | Source inventory, content pinning and inlining, continuous rescan |
| AST06 | Weak Isolation | High | Skill runs unsandboxed on the host | Containerisation, Docker sandboxing |
| AST07 | Update Drift | Medium | A reviewed skill silently changes under the same name/version | Immutable pinning, hash verification |
| AST08 | Poor Scanning | Medium | Review relies on regex/pattern matching only | Semantic + behavioural multi-tool pipeline |
| AST09 | No Governance | Medium | No inventory, no approval trail, no audit logging of what skills ran | Skill inventories, agentic identity, audit logging |
| AST10 | Cross-Platform Reuse | Medium | The same skill ported across ecosystems, re-introducing the flaw | Universal skill format with per-platform verification |

## Why the security team cares about this

Two directions, both relevant to this skill:

1. **Auditing a skill before you run it.** A security-team skill executes shells, hits
   networks and handles credentials — it is the highest-privilege skill category there is
   (AST03 by construction). Anything installed from a marketplace gets the same review you
   would give a binary: read every script it will execute, check what it phones home to,
   pin the commit (AST07), and prefer a version you can diff.
2. **Auditing agent skills as a target class.** If the engagement is about an AI product,
   its skill/plugin ecosystem is in scope as software: manifest injection (AST04), runtime
   instruction fetch (AST05), and over-broad permissions (AST03) are findings for the fix queue,
   not configuration opinions.

## Pre-install checklist

- [ ] Every executable file read, not just `SKILL.md`
- [ ] Network destinations listed — where does it send data? (AST01/AST05)
- [ ] Credentials it wants vs credentials it needs (AST03)
- [ ] Source pinned to a commit or tag, hash recorded (AST07)
- [ ] Runs sandboxed, not on the host, if it executes untrusted code (AST06)
- [ ] Present in an inventory with an owner and a review date (AST09)

Pair with [`skillspector.md`](skillspector.md) for the automated first pass; that scanner
covers pattern-level detection and is explicitly weak against AST08-style bypasses, so it
is a filter, not the review.
