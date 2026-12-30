---
name: software-engineer
description: >-
  Software engineering toolkit, one skill with sub-skill groups. (1) devops: infra changes on real
  machines in a fixed order with a before/after/rollback report, what goes up in a release, the system
  diagram; (2) qa: test evidence for web portals, Q&A answer review, Excel-import test sets, the result on
  the Jira ticket; (3) containers: install the tools, a small non-root image, a security audit, reclaim
  Podman disk; (4) dependency-vuln-explainer: does a Dependabot alert / CVE reach the app, fix ranked;
  (5) release-docs: the release report for the PM, BA and QA; (6) flow-coder: the flow first, then
  data-driven code with no hardcoded values, plus its agent; (7) i18n: English and Thai from the first
  commit, with a catalog check; (8) system-design: a kept PoC or a system that grows gets setup questions
  and an approved architecture before code. Use WHENEVER the work is "turn the PoC into a product",
  "system design", "set up the project", "ออกแบบระบบ", "ssh to the server", "root cause", "what's in
  release X", "update the system diagram", "test evidence", "QA report", "ลงผลเทสในตั๋ว", "install
  podman", "write a Dockerfile", "scan this image", "container security audit", "is this CVE real for
  us", "the release report", "เอกสาร release", "implement a feature", "add a feature", "fix this
  feature", "ทำฟีเจอร์", "design the flow then code", "flow first", "no hardcode", "ออกแบบ flow ก่อนเขียนโค้ด",
  "EN / TH", "language switcher", "i18n", "ทำสองภาษา". Read the group's SKILL.md before acting.
---

# software-engineer: sub-skills

| When the work is… | Read |
|---|---|
| A PoC to turn into a product, system design, project setup, a change that adds a part, stored data, sign-in or roles, deployment or new sections: before any of its code | [`system-design/SKILL.md`](system-design/SKILL.md) |
| ssh / infra change, root cause, what's in a release, the system or network diagram | [`devops/SKILL.md`](devops/SKILL.md) |
| Test evidence, a QA report, an import test set, a pre-meeting answer review, the result on a ticket | [`qa/SKILL.md`](qa/SKILL.md) |
| Container tools, a Containerfile / Dockerfile, a container security audit, Podman disk | [`containers/SKILL.md`](containers/SKILL.md) |
| A Dependabot alert, a CVE / GHSA, "does this vuln reach us" | [`dependency-vuln-explainer/SKILL.md`](dependency-vuln-explainer/SKILL.md) |
| The release report for the PM / BA / QA | [`release-docs/SKILL.md`](release-docs/SKILL.md) |
| Write or change code (a feature, endpoint, screen or script): flow first, every case run on the real app, no hardcoded values (the `flow-coder` agent) | [`flow-coder/SKILL.md`](flow-coder/SKILL.md) |
| A new site or app people outside the team see, a second language, a language switcher, translated messages, Thai dates | [`i18n/SKILL.md`](i18n/SKILL.md) |

Security findings on the team's own systems come from [`security-team`](../security-team/SKILL.md),
which runs only when the user calls it; never start it from here. Its confirmed findings arrive as fix
tickets: fix them with the group that owns the layer (code, `devops`, `containers`, a dependency), then
hand the retest to `qa`.

Product chain: `system-design` → [`design`](../design/SKILL.md) → `flow-coder` and `qa`, one part at a time
→ `devops`.

Release chain: `devops-release-scope` collects what goes up (`scope.md`), `release-docs` writes the
document, `documentation-doc-style` renders it.

## Rules every sub-skill keeps

- **PoC code is evidence, not the codebase.** A kept PoC goes through [system design](system-design/SKILL.md)
  and is built new in its own folder.
- **In another team's repo, its own rules win** where they conflict with these (its `CLAUDE.md` may
  keep comments). Name the rule you dropped in the report.
- **No comments in code.** Names and structure carry the meaning; the why goes in the commit message,
  the PR or the SKILL.md. Only what a tool needs stays: shebang, encoding line, the PEP 723 `# /// script`
  block, lint and type pragmas (`noqa`, `type:`, `pragma:`, `eslint-disable`, `shellcheck`). Docstrings
  are documentation, not comments. Check with [`scripts/no_comments.py`](scripts/no_comments.py); the plugin
  runs it as a PostToolUse hook on every Write/Edit and on the lines a Bash command adds, subagents included (a `.allow-comments` file in
  the project root turns it off). An Agent brief for code work states the rule: the agent never reads this file.
  In a repo whose convention keeps a kind of comment (ticket keys), that convention wins: `--allow <regex>`.
- **Python runs through uv**: `uv run --no-project python <script>`, or `uv run --script` for a PEP 723
  script. Never a bare `python` or `pip install` into the system interpreter.
- **English and Thai by default.** A new product with screens ships in both, English first
  ([`i18n`](i18n/SKILL.md)). Skip it when the user names one language or the product already exists in one.
- **Elements get their ids at design time.** Design, code and tests share `design/elements.toon`
  ([testable elements](qa/test-design/references/testable-elements.md)).
- **Ground every fact in the source**: the ticket, the command output, the PR. Never invent a number.
- **Read-only first, approval before change**: anything that touches a real machine, deletes, installs
  or posts shows the plan or the dry run and waits for a yes.
- **Reuse before building**: one renderer (documentation's `build_doc.py`), one script per job, stdlib
  unless the group's CI already pins a dependency.
- No real hosts, company names, people or client data in a template or example. Mock names use the
  markers of [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).

## Tests

Each group has its own CI workflow (`.github/workflows/<group>.yml`); from the group's folder:

```bash
uv venv && uv pip install --no-build <pins from .github/workflows/<group>.yml>
uv run --no-project python -m pytest -q
```

The comment rule, from this folder: `uv run --no-project python scripts/no_comments.py --selftest`, then
without flags to check every tracked file.
