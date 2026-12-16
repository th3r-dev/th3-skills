---
name: qa-evidence
description: >-
  Evidence that a piece of work does what it claims, checked against the expected result before
  anyone calls it done: every claim from the ticket becomes a case whose Expected is what the
  feature shows (a label on screen, a field value, a row, a parsed file), not that a tool ran;
  the screenshot is read back against that Expected; verify_evidence.py fails the run on a
  tool-only Expected, an empty Actual, a broken link or an unread screenshot. Ships one collector,
  the export-button walk (CSV / Excel / PDF / Print on a signed-in CDP Chrome) with its .xlsx report
  (make_qa_report.py). Use WHENEVER the work is test evidence, "หลักฐานการทดสอบ", "show feature A
  works", "prove the fix", "evidence for OCM-123", "is this evidence enough", "review this run",
  "test the Export Excel/PDF/CSV buttons", "QA test report xlsx", "ทดสอบปุ่ม Export", "make_qa_report",
  or before a result goes on a ticket.
---

# QA evidence: show the feature, then check what was shown

A run is evidence only when each feature case shows the thing the ticket asked for. "The request's
asserts pass", "HTTP 200", "APPLY committed" prove the tool ran; they are setup, not proof.

```bash
S=skills/shipped/software-engineer/qa/evidence/scripts
uv run $S/verify_evidence.py <run> [--claims <run>/claims.txt] [--out <path>]   # exit 0 only on PASS
```

1. **Claims first, from the ticket.** Write `claims.txt`, one acceptance claim per line ("cancel via
   API logs 'ยกเลิก น.ม.1 ผ่าน API ภายนอก ASLC'"). Every claim needs at least one verified feature case.
2. **One case per observable result.** `expected` names what is on screen or in the data: the text,
   the value, the row count. Quote the text that must appear ('...'); the verifier looks for it in
   Actual. Steps that only prepare or clean up get `kind: setup | teardown | hygiene`; they must pass
   but never count as proof.
3. **Collect with any tool** (Playwright, bru, SQL, the export collector below) into the results
   contract. Shoot the screen **after** the expected text is on it: wait for it, not for a timer.
   A loading skeleton, a dimmed modal or a fading alert is not evidence. **A screenshot is a capture of
   the app under test**, written once by the capture and never overwritten. A figure that can never be
   on a screen (a DB count, an API body, a parsed file) may be drawn as a card, but only into
   `cards/<step>-<what>.png`, listed in `data` next to the JSON it was drawn from, never in `screenshot`.
4. **Read every screenshot back.** `verify_evidence.py <run> --todo <run>/readback.csv` lists only
   the screenshots not read yet or changed since (by `sha`), so a second round opens only those. A fresh reader (cheapest vision tier; see
   [agent-kit cost](../../../agent-kit/cost/SKILL.md)) gets each image with **only its Expected**, not
   the Actual, and writes `seen.csv`: `step,screenshot,seen,sha` (the `sha` copied from the todo row) with `yes: <what is on screen>`,
   `no: <what is there instead>`, or `card: <what it is>` when the image is text or data drawn on a
   plain page rather than the app's own screen. The reader judges cards only in `data`.
5. **Write the line the report prints.** `actual` is the trace (env vars, tables, files, row counts) for
   the verifier and the developer. `said` is what a tester writes in the sheet: what the user sees and
   what is left to do, one or two sentences, in the team's language (Thai through the `kien-thai`
   rules, technical terms like Config, Deploy, API stay English). No variable, table, file, path,
   `key=value`, image tag or command in it; the verifier fails a `said` that has one, and lists under
   *Report wording* every step whose `actual` reads like a log and has no `said`.

   | | |
   |---|---|
   | `actual` | pod document-service has no env FEATURE_X_ENABLED (env \| grep empty), the scheduler starts only when true; trx_event has no actor 'system'; rules in cfg_setting all enabled=false |
   | `said` | ยังไม่ได้ Set Config บน Non-Prod ระบบจึงยังไม่เปลี่ยนสถานะให้เอง รอ DevOps เปิดแล้วทดสอบซ้ำ |

6. **Verify, then hand over.** `verify_evidence.py` writes `verify.md`. PASS → build the report /
   [`ticket-report`](../ticket-report/SKILL.md). FAIL → fix the collection (selector, wait, date range,
   link) and re-run that step; a real app bug stays FAIL with its evidence. A `no` on a true capture
   means the Expected or the verdict is wrong, not the picture: a 404 route that falls back to the
   Dashboard is proven by the Dashboard capture plus the response in `data`. Never redraw a capture so
   the reader says `yes`.

## Running it with agents, cheaply

Measured on a 15-item run ($112): workers were 68% of the spend, the screenshot reader 4%. A worker's
cost is turns × context, so cut both (and follow [agent-kit cost](../../../agent-kit/cost/SKILL.md)):

- **One capture script per item, run whole.** The worker writes `scripts/<item>.py` (sign-in reuse,
  each step, its screenshot, its `data/*.json`, the results rows) and re-runs it; it doesn't drive the
  app one Bash call at a time. 60 to 110 turns at 150 to 290k context was the norm otherwise.
- **The worker doesn't open its own screenshots.** The reader does, at the cheapest vision tier; an
  image a worker reads stays in its context for every later turn. Trim Bash output (`| tail -20`).
- **Workers get only the tools they use** (`tools:` in the agent file: Bash, Read, Write, Edit). A
  general-purpose agent starts at 47 to 64k tokens of tool and skill listings before its first step.
- **Read back each item as soon as it finishes, and send its fixes at once.** A subagent's cache lives
  about 5 minutes: 12 of 13 fix messages sent after the whole fan-out ended woke a cold worker that
  rewrote 114 to 244k tokens at the cache-write price before doing anything ($16.6 of the run). Past
  that window, give the fix list to a fresh agent with a short brief and the item's script instead.

**Reviewing someone else's run is read-only.** The verifier reads and writes only inside the folder
it runs from, so run it from a parent that holds both the run and a folder of your own, point `--out`
there, write `seen.csv` into the run only when the run is yours, and change nothing in the source
session or its environment.

## Results contract (what the verifier reads)

`<run>/results.toon` (a list of flat rows) or `results.csv`, one row per step:

| field | meaning |
|---|---|
| `step`, `title`, `status` | `status` PASS/FAIL/BLOCKED; only PASS passes |
| `kind` | `feature` (default) · `setup` · `teardown` · `hygiene` |
| `claim` | the line of `claims.txt` this case proves |
| `expected`, `actual` | what should show · what did show (never empty) |
| `said` | the line the report prints, written like a tester (step 5); `make_qa_report.py` and project builders use it before `actual` |
| `screenshot`, `data` | paths relative to the run, `;` between several; each must exist |

The verifier also reads the export collector's `evidence/index.csv` + `steps.csv` directly.

| verdict | when |
|---|---|
| FAIL | any step not PASS, empty Actual, missing linked file, feature case with a tool-only Expected or no evidence, quoted text not in Actual, a screenshot read as `no` or `card`, a screenshot path under `cards/`, no feature case at all, a claim with no verified case |
| UNVERIFIED | otherwise, a screenshot nobody read back yet |
| PASS | everything else |

## Collector: export buttons

**In** a list of pages × formats on one environment · **Out** `<run>/` with `cases.json`,
`evidence/` (one folder per case: `steps.csv`, `run.json`, the downloaded file, `screenshots/`),
and the report `.xlsx`.

```bash
RUN=qa-reports/<run>                      # change this line only
# a Chrome with remote debugging, signed in by a person:
#   chrome --remote-debugging-port=9222 --user-data-dir=~/.cache/qa-chrome [--headless=new]
uv run $S/collect_export.py $RUN/cases.json $RUN/evidence                 # all cases
uv run $S/collect_export.py $RUN/cases.json $RUN/evidence <slug>          # re-run one; the others stay
uv run $S/verify_evidence.py $RUN
uv run $S/make_qa_report.py $RUN/evidence --out $RUN/<name>.xlsx \
    --title "<Summary title>" --env UAT --date "NOV 9, 2026" \
    [--only-sheets "reports export excel"] [--labels references/labels-th.json]
```

The scripts only read and write **inside the folder they run from** (`cases.json`, the evidence dir,
`--out`, `--labels`); run them from the repo root.

1. **Inventory from source, not from clicking around.** The app's menu / route config plus the page
   templates show which pages carry an export bar. Re-check before each run; the page set changes.
2. **Write `cases.json`.** One case per page × format. `sheet` names the group a case belongs to.
   `references/cases-example.json` has the shape; `references/ui-th.json` shows a Thai `ui` block.
3. **Sign in first.** A person signs the CDP profile in. An agent never types a password into a
   login form unless the owner authorised that exact run, reading it from a gitignored config.
4. **Collect, then read every FAIL.** The cause sits in `run.json` → `net`. Fix our side first
   (date range, selector, waits, row selection); a real app bug stays FAIL with that evidence.
5. **Verify, build the report, hand it over.** Upload to a shared drive through its own file chooser,
   then confirm the file is there at the same size.

Report contract (`make_qa_report.py`): `evidence/index.csv` (`no,title,folder,result` required ·
`sheet` · `said` (printed) · `actual` (fallback) · `expected` · any other column shows on Summary), `evidence/environment.csv`
(`key,value`), `evidence/<folder>/steps.csv` (`step,action,result,evidence`, `evidence` = PNG path
relative to `<folder>`). A hand-made run that follows these columns gets the same workbook.

## Two export mechanisms that look identical on screen

- **Queued**: the click sends `POST …<ui.enqueue_path>` with the report type and format → an alert
  ("queued") → a queue modal → download from the queue row once it says success. Each export leaves
  a job in the queue, which is the only side effect. `kind: auto` detects it.
- **Direct**: a synchronous blob `GET <url><ui.export_path>?format=…`. PDF is often labelled
  **"Print"** here, not "Export PDF" — the default button regex covers both.
- **Viewer** (`kind: stimulsoft`): a row button opens a report viewer; its Save menu → a PDF item →
  an export-settings dialog → OK is the download. Set `open` to the row button text.

## Traps

- **An empty table has three indistinguishable causes** — genuinely empty, a scope clamp returning
  200 with zero rows, or a 403. Never record "no data" as a pass without a row count on screen
  (`ui.rows_regex` picks it up from the page text).
- **Pick a date range that returns rows** before blaming the export; test data is sparse.
- **Prod safety.** Click only the filter, the query button, row checkboxes, the export button, the
  alert's OK and the queue download. Never save, submit, confirm or delete. Never press Enter outside
  the date inputs. Prod downloads hold real data: they stay local, only the workbook is shared, and
  `~/Downloads` is cleaned afterwards.
- **One collector at a time.** Every CDP client sets Chrome's download behaviour, so a second client
  sends the first one's files to `~/Downloads` and leaves it a 0-byte copy.
- **"not successful" contains "successful".** The queue status check looks for the failure words
  first (`ui.failure_words`), in any language.
- **Large tables need a narrow range.** Too wide a range returns a "too much data" 400, and a PDF of
  thousands of rows can stay at "PROCESSING 100%" forever while Excel works. Record it as a finding.
- Put each FAIL's cause into `cases.json` `"note"`, then run `collect_export.py … --index-only`: that
  rewrites `index.csv` without opening a browser, and the note becomes the case's Actual Result text.
- Screenshots are embedded in the `.xlsx`; gitignore `evidence/**/screenshots/` and re-run the
  collector before rebuilding from a fresh clone.
