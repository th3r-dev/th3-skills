---
name: documentation
description: >-
  Documentation toolkit, one skill with sub-skills. (1) doc-style: write and build documentation for any
  work product (API, deploy or update, system, feature, release, test round) in one house style, eight
  fixed skeletons with the format researched first, a cut per reader (developer report with everything, PM report with value and a summary, BA, QA, ops, executive, customer), a TH Sarabun theme with change highlighting, a PDF (DOCX on request) from one
  Markdown source, a centered cover, versions only when asked, a page break before every # and ## heading, every part editable by the
  user; (2) mom-report: minutes of meeting from notes, a NotebookLM summary or a recording, with the
  transcript and exact wording pulled through the nlm CLI, names and quotes checked, no bold, humanized;
  (3) manday-evaluation: a timesheet or work log to a Man-days Evaluation, date merged per day, subtotals
  per project computed by script, same theme; (4) pdf-operations: merge, split, extract, reorder, rotate or overlay PDF pages
  through an existing pdf-lib pipeline instead of reimplementing it. Use WHENEVER the user wants to
  document, write up, report on or hand over something ("write an API spec", "เขียนเอกสาร",
  "ทำรายงานอัปเดต", "make a user guide", "changelog for this release", "developer report", "PM report",
  "สรุปให้ PM", "BCP / DR plan", "แผน BCP", "this document is hard to read", "export as PDF and Word", "ทำ MOM", "สรุปการประชุม", "minutes of meeting", "man-day evaluation", "ทำ man-day", "สรุป timesheet"),
  make a document match the house style, or merge / split / rotate / stamp PDFs. Read the sub-skill's
  SKILL.md before acting.
---

# documentation: sub-skills

| When the work is… | Read | Scripts |
|---|---|---|
| "write an API spec", "เขียนเอกสาร", "user guide", "README", "changelog", "BCP / DR plan", "แผน BCP", "export as PDF and Word" | [`doc-style/SKILL.md`](doc-style/SKILL.md) + [`references/doc-types.md`](doc-style/references/doc-types.md) | `doc-style/scripts/build_doc.py` (Markdown → HTML/PDF/DOCX) |
| "developer report", "PM report", "BA / QA brief", "runbook", "executive summary", "สรุปให้ PM" | [`doc-style/SKILL.md`](doc-style/SKILL.md) + [`references/audiences.md`](doc-style/references/audiences.md) | `doc-style/scripts/build_doc.py` |
| "ทำ MOM", "สรุปการประชุม", "รายงานการประชุม", "minutes of meeting", "MOM from NotebookLM" | [`mom-report/SKILL.md`](mom-report/SKILL.md) + [`references/nlm.md`](mom-report/references/nlm.md) | `doc-style/scripts/build_doc.py`, `nlm` CLI |
| "man-day evaluation", "manday", "ทำ man-day", "timesheet", "สรุป timesheet", "บันทึกและประเมินงาน" | [`manday-evaluation/SKILL.md`](manday-evaluation/SKILL.md) + [`references/timesheet-schema.md`](manday-evaluation/references/timesheet-schema.md) | `manday-evaluation/scripts/manday.py` (JSON → Markdown, `--selftest`), then `doc-style/scripts/build_doc.py` |
| "merge these PDFs", "split into pages", "rotate / reorder pages", "stamp an overlay" | [`pdf-operations/SKILL.md`](pdf-operations/SKILL.md) | none: reuses the project's `pdf-lib` pipeline |

They chain: `doc-style` builds the PDF (and `mom-report` and `manday-evaluation` build through it); `pdf-operations` merges it with annexes or stamps it.

## Rules every sub-skill keeps

- **Ground every fact in the source.** A document states only what the code, ticket or output shows.
- **Versions only when asked.** No version number or revision table unless the user wants one.
- **Reuse before building.** One theme file, one existing PDF pipeline; no second copy of either.
- **Prose is humanized before hand-over.** English and Thai paragraphs go through [tubsub](https://github.com/th3r-dev/tubsub) when it is installed. Facts, tables and code are never rewritten.
