---
name: software-engineer-qa
description: >-
  QA toolkit for web portals, built from a Thai-government integration project and generalised:
  (0) test-design — onboard on the business per feature, design cases with condition / decision /
  state-transition tables, find what no case covers and why past defects got through; (1) answer-review — review the prepared answers in a meeting Q&A sheet through four lenses
  (business · program · data · operation) and write one Remark per row; (2) evidence — every
  claim from the ticket shown as a case whose Expected is what the feature shows, screenshots read
  back, verify_evidence.py fails tool-only proof; ships the export-button walk and its .xlsx report; (3) excel-import — design, preflight, run and
  verify a test set for an Excel-template import (validate → submit → database); (4)
  ticket-report — post a QA / retest result on a Jira ticket in the team format with screenshots
  inline. Use WHENEVER the work is test case design, a decision table, a state transition, a test gap or
  escaped-bug root cause, UI test automation, selectors, locators, test ids, test evidence, a QA report, test case design for an import,
  a pre-meeting answer review, "ทดสอบ", "หลักฐานการทดสอบ", "test report", "ลงผลเทสในตั๋ว", or
  "review the Q&A before the meeting". Read the sub-skill's SKILL.md before acting.
---

# qa — sub-skills

| When the work is… | Read | Scripts |
|---|---|---|
| "design test cases for feature X", "decision table", "state transition", "what did our cases miss", "ทำไมบัคนี้หลุด" | [`test-design/SKILL.md`](test-design/SKILL.md) + [`references/techniques.md`](test-design/references/techniques.md) | `test-design/scripts/coverage.py` (gaps · root cause · `--selftest`) |
| "make this screen testable", "which selector", "data-testid", "prepare for automation", "ใส่ id ให้ automate" | [`testable-elements.md`](test-design/references/testable-elements.md) | `test-design/scripts/elements.py` (map · map vs code · `--selftest`) |
| "are these prepared answers safe to say in the meeting", "review the Q&A tab", "ลง remark ให้ Q&A" | [`answer-review/SKILL.md`](answer-review/SKILL.md) + one lens per agent under [`answer-review/lenses/`](answer-review/lenses/) | `answer-review/scripts/qa.py` (`pull` · `merge` · `selfcheck`) |
| "show feature A works", "is this evidence enough", "review this run", "test the Export Excel/PDF/CSV buttons", "ทดสอบปุ่ม Export" | [`evidence/SKILL.md`](evidence/SKILL.md) | `evidence/scripts/verify_evidence.py` (claims vs evidence) · `collect_export.py` (CDP walk) · `make_qa_report.py` (xlsx) |
| "test the xlsx import", "test cases for the import template", "are all dropdown values usable" | [`excel-import/SKILL.md`](excel-import/SKILL.md) + [`references/test-design.md`](excel-import/references/test-design.md) | `excel-import/scripts/run_web.py` (login · run · report) with a project `adapter.py` (contract: `adapter_example.py`) |
| "post the test result on PROJ-123", "retest done, log it on Jira", "รายงานผลเทสลงตั๋ว" | [`ticket-report/SKILL.md`](ticket-report/SKILL.md) + [`references/format.md`](ticket-report/references/format.md) | `ticket-report/scripts/ticket_report.py` (`draft` · `post` · `--selftest`) |

They chain: `test-design` writes each case with an observable Expected, which the evidence run is
checked against ([`evidence`](evidence/SKILL.md) `verify_evidence.py`). `evidence` and a page-timing run produce the evidence folder that
`ticket-report` drafts from (`steps.csv` / `results.json` → one case); `excel-import`'s
`report.xlsx` and screenshots become a ticket's `cases.json` evidence.

A security fix from [`security-team`](../../security-team/SKILL.md) is retested like any
ticket: replay its reproduce steps on the fixed build and post the result with `ticket-report`, fixed or
still reproducible. security-team runs only when the user calls it.

## Rules every sub-skill keeps

- **No comments in code** ([the group rule](../SKILL.md#rules-every-sub-skill-keeps)); the plugin's PostToolUse hook blocks a Write or Edit that adds one.
- **A person signs in; the agent never types a password into a login form.** Sessions are
  reused from a signed-in CDP Chrome or a saved Playwright storage state outside the repo.
- **Read-only on production.** Click only filters, query buttons, export buttons and queue
  downloads; never save, submit, confirm or delete on prod. Synthetic import files are
  validated, never submitted.
- **Evidence over claims.** Every PASS shows what the feature does, not that a tool ran, and
  passes `evidence/scripts/verify_evidence.py` before it goes on a ticket. It carries a screenshot read back against its Expected and a parsed file or a response
  body. A screenshot is a capture of the app, never a card drawn from data and never overwritten;
  a drawn card goes in `cards/` as data beside the capture; every FAIL carries the cause (`run.json` → `net`, the validate body, the DB row). An
  empty table is not a pass without a row count on screen.
- **The report reads like a tester wrote it.** Sheets and tickets print `said`, not the trace: what
  was seen and what is left ("ยังไม่ได้ Set Config บน Non-Prod"), never env names, tables, files or
  commands. The trace stays in `actual` and `data` for whoever fixes it ([evidence](evidence/SKILL.md) step 5).
- **Draft, show, then post.** Nothing lands on a ticket or a shared sheet before the owner has
  read the draft (`ticket-report.md`, `plan.json`).
- **Secrets stay out of the repo and out of the output.** Account files live under `~/.config`
  or a gitignored folder; the one exception (dev/uat Test Data on a ticket) is explicit and
  cannot be switched on for master/prd.
- **Scripts run with `uv run <script>`** (PEP 723 inline dependencies) from the repo root;
  Playwright needs an installed Chrome (`channel="chrome"`) or `playwright install chromium`.

## Tests

```bash
cd skills/shipped/software-engineer/qa && uv run --no-project python -m pytest -q     # needs: pytest openpyxl pillow
```
