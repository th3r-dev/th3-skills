<p align="center"><img src="assets/hero.svg" width="100%" alt="documentation: Any work product, documented one way. House-style docs and minutes to a versioned PDF, then PDF work through the existing pipeline."></p>

# documentation

Documentation toolkit, one skill with sub-skills.

| Sub-skill | What it does |
|---|---|
| [`doc-style`](doc-style/SKILL.md) | Documents any work product (API, deploy, system, release) in one house style: seven document skeletons, a TH Sarabun theme with change highlighting, and Markdown → a versioned PDF (DOCX on request) in one command |
| [`mom-report`](mom-report/SKILL.md) | Minutes of meeting from notes, a NotebookLM summary or a recording: the transcript pulled with the `nlm` CLI, names and quotes checked against it, built in the house style |
| [`manday-evaluation`](manday-evaluation/SKILL.md) | A timesheet or work log becomes a Man-days Evaluation: the date merged per day, a subtotal per project and a grand total computed by the script, in the house theme |
| [`pdf-operations`](pdf-operations/SKILL.md) | PDF manipulation with `pdf-lib`: merging, splitting, extracting/reordering, rotating pages and drawing overlays through the existing pipeline |

The agent's instructions are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill documentation
```
