---
name: documentation-mom-report
description: >-
  Turn a meeting into a Minute of Meeting (MOM) in the documentation house style: a NotebookLM summary,
  raw notes, a transcript or a recording becomes a PDF (DOCX on request, versioned only when asked) built by
  doc-style's builder. Pulls the transcript and the exact wording from NotebookLM with the `nlm` CLI when a
  notebook exists, checks every name, number and quote against it, writes plain prose with no bold, and
  runs it through humanizer / kien-thai. Use WHENEVER the user wants minutes or a meeting report: "ทำ MOM",
  "สรุปการประชุม", "รายงานการประชุม", "minutes of meeting", "meeting summary to PDF", "MOM from NotebookLM",
  "สรุปจากเสียงประชุม", "แก้ MOM ฉบับก่อน", or hands over a rough write-up to reformat as minutes.
---

# MOM report

A Minute of Meeting records what was decided and who does what next, so someone who missed the meeting
can act on it. It is a doc-style document: the same theme, the same builder, the same optional
versions and page-break rules. Minutes have no cover page, so keep `cover: false` in the front matter. Read [`../doc-style/SKILL.md`](../doc-style/SKILL.md) once. This file adds only what a
MOM needs on top of it.

## Work like this

1. **Collect the sources.** Rank them: the user's own notes, then the transcript or recording, then a
   NotebookLM or other AI summary. The user's notes win on names, owners, numbers and decisions. The
   summary supplies structure and coverage. The transcript settles any disagreement between the two.
2. **Pull from NotebookLM when a notebook exists.** If the user names a notebook, or one holds the
   recording, transcript or slides, use the `nlm` CLI as in
   [`references/nlm.md`](references/nlm.md): export the transcript, ask the notebook for decisions,
   owners and dates with citations, and keep the raw text in `work/mom/`. Uploading a recording that is
   not in NotebookLM yet sends it to Google, so ask before you do it. With no notebook and no `nlm`, work
   from what the user gave you.
3. **Get the header.** You need Meeting Name, Date, Time, Venue and Attendees. Ask for a field the
   sources do not give. If the user wants it built unattended, write `[ต้องยืนยัน]` in its place.
4. **Write the Markdown** to [`references/mom-template.md`](references/mom-template.md). The template is
   a default, so leave out sections the meeting did not have, and keep any rename, reorder or extra
   section the user asks for on every later version.
5. **Check the wording against the transcript.** Spell every person, system and product name the way the
   user's notes or the transcript spells it. AI summaries routinely get Thai names and system names
   wrong. A quote goes in only if it appears in the transcript, and it is copied word for word. Numbers,
   dates and counts match the source. List the names you are unsure of and ask.
6. **Humanize.** English paragraphs go through `humanizer`, Thai paragraphs through `kien-thai`, when
   those skills are installed. Facts, names, tables and quotes are not rewritten.
7. **Build**, PDF by default:

   ```bash
   D=<path to documentation>/doc-style
   uv run $D/scripts/build_doc.py work/mom/mom-<yyyymmdd>.md --out work/mom            # PDF
   uv run $D/scripts/build_doc.py work/mom/mom-<yyyymmdd>.md --out work/mom --formats pdf,docx   # Word copy, only when asked
   ```

8. **Hand over** the file and one line naming anything guessed or still `[ต้องยืนยัน]`.

## Style

- No bold in the text. Do not use `**` or `__` anywhere in the Markdown. Headings, the header table and
  table header rows already carry the weight. A label becomes a table column or plain text followed by a
  colon.
- Plain black on white, from the doc-style theme. No colored headings, banners or accents. Color is used
  only for the `[+]` / `[~]` / `[-]` marks on a revised MOM.
- Thai headings carry the English term in parentheses: `# 2. รายการสิ่งที่ต้องทำ (Action Items)`.
  Practitioners' English terms stay in English inline (Back-end, Master Data, Production, Ticket).
- Each `#` section starts a new page, as do `##` subsections. Keep the action items in one table with a
  workstream column, which gives one page per section rather than one per workstream.
- One task per row: what, owner by name or role, due date, status. A task with no owner says `-`, never a
  guessed name.
- Minutes, not a transcript. Write one or two sentences per item and record the decision rather than the
  discussion.
- Mock names in examples and tests follow [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).

## Revisions

A MOM that comes back with corrections is fixed in the Markdown and rebuilt, never patched in the PDF.
The template shows a versioned MOM; leave `version` and the revision table out unless the user asks for
versions. When they do, corrections bump the minor number (`v1.0` → `v1.1`). If the minutes are re-issued after attendees sign
off, bump the major (`v2.0`). Add the revision row and mark each changed table row `[~]`, `[+]` or `[-]`.

## Check before handing over

```bash
grep -nE '\*\*|__' work/mom/mom-<yyyymmdd>.md          # must print nothing
grep -n 'ต้องยืนยัน' work/mom/mom-<yyyymmdd>.md         # each hit is named in the hand-over line
```

A finished build to compare against is in [`examples/progress-sync/`](examples/progress-sync/README.md).
Then open the PDF. The header (and the revision table, when versioned) is on page 1, every name matches the sources, every
quote is in the transcript, and a version in the file name matches the last revision row.
