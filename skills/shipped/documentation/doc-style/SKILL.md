---
name: documentation-doc-style
description: >-
  Write and build documentation for any work product (an API, a deploy or update, a system, a feature, a
  release, a test round) in one consistent house style, and output a PDF (DOCX on request) from a single
  Markdown source, researched against the standard format for its type first. Use whenever the user wants to document, write up, report on, or hand over something:
  "write an API spec", "เขียนเอกสาร", "ทำรายงานอัปเดต", "document this endpoint", "make a user guide",
  "write the README", "changelog for this release", "system overview for onboarding", "report for the
  client", "BCP / DR plan", "แผน BCP", "this document is hard to read", "developer report", "PM report", "executive summary", "สรุปให้ PM", "รายงานสำหรับ dev", "export as PDF and Word", or asks to make an existing document match the house style. Covers
  eight document types (report/change record, API reference, user guide/quickstart, FAQ,
  architecture/onboarding, README, changelog, BCP / DR plan) with fixed skeletons, and a theme of TH Sarabun fonts, a
  plain black/grey palette, and green/yellow/red change highlighting. Thai-first headings; English works
  the same way.
---

# Doc Style Builder

One method, eight skeletons, one theme. The value is **consistency**: a reader who has seen one document
of a type can find what they need in the next one without reading it, and a revision shows exactly what
changed.

## Work like this: gather → ground → research the format → summarize → confirm → build

The usual failure is a document that looks right and describes the system wrongly. Avoid it in this order:

1. **Gather.** Collect what the user points at: code, an OpenAPI file, logs, screenshots, notes, an older version of the document.
2. **Ground.** Check each fact against the real thing before writing it: the controller and DTO for an API,
   the server's own output for a deploy, the running screen for a guide. When the user's notes and the
   system disagree, the system wins. Tell the user about the conflict.
3. **Pick the reader and the type.** Decide who reads it (developer, PM, BA, QA, ops, executive,
   customer) from `references/audiences.md`, then pick the type from `references/doc-types.md`. The reader
   decides the depth: a developer report shows everything, a PM report shows value and a summary. With
   several readers, write the developer report first and cut the others from it.
4. **Research the format.** Reuse before searching: a skeleton in `references/doc-types.md`, then an earlier
   document of the same type in the user's project, then a template the client or their regulator already
   requires. When none of them covers this type, or the user says the document is hard to read, search for
   how the type is normally written: the published standard first (NIST, ISO, the national body for a
   government client), then one or two practitioner sources. Open the source itself; a search summary is
   not evidence. Take section order, what goes in the body or the appendix, and how a step is written.
   Facts about the user's system never come from this step. Name the sources in the hand-over, and offer
   to add the skeleton to `doc-types.md` when the type is likely to come back.
5. **Summarize.** List the sections, the tables, and what changed since the last version, as a short
   scannable list.
6. **Confirm.** Show the summary and wait for a go-ahead, unless the user said to just build it.
7. **Build.** Write the Markdown to the skeleton, then run the builder (below).

## House rules

- **Short and finished.** A document says what was done, where, and what the result was. Leave out the
  working: raw logs, dead ends, the tools you happened to use.
- **Every claim has evidence.** A result row points to a screenshot, a response, or a command output. A check
  with no evidence stays in the table as `ยังไม่มีหลักฐาน` / "no evidence yet". It is never dropped and never
  marked as passed.
- **Screenshots prove where they were taken.** The address bar or the shell prompt is visible.
  Keep at most about four per target.
- **Readers outside the team see nothing internal.** No internal paths, config-section names, ticket
  shorthand or chat handles. Use real usernames only when the reader needs them to log in, and name issue
  owners by role ("IT ของลูกค้า", "ทีมพัฒนา").
- **Unknown is `-`, never invented.** A production URL that does not exist yet is `-`.
- **Blank is not zero.** An empty value stays empty or `-`. Never write `0` for "not measured".
- **No version by default.** Leave out `version` and the revision-history table; the date on the cover and
  in the file name says which copy this is. Add both only when the user asks, or when an existing document
  already has them. Then front matter carries `version: v1.0`; the builder puts it in
  the file name and refuses any other shape (`1.0.0`, `v1`). The first issue is `v1.0`. Each edit after a
  hand-over bumps the minor number (`v1.0` → `v1.1`); a re-issue, a sign-off or a rewrite of the scope
  bumps the major and resets the minor (`v1.4` → `v2.0`). A draft nobody has received yet keeps its number.
- **Revisions are visible in a versioned document.** Add a revision-history row for the new version (`Version | วันที่ | ผู้เขียน |
  รายละเอียด`), mark changed table rows `[+]` / `[~]` / `[-]`, and include the legend once (see
  `references/theme.md`). Keep removed rows in the table, struck through; do not delete them.
- **The user can change any part.** Skeletons, section titles and order, fixed labels, the header fields,
  wording, the reader cut, the theme tokens: all of them are defaults. When the user edits something, keep
  the edit on every later rebuild and never restore the skeleton's version. Make edits in the Markdown
  source, which is the one master, and bump the version if the document has one. When someone edits the DOCX in Word, carry their
  changes back into the Markdown before the next build so a rebuild does not wipe them.
- **Dates.** Thai readers get Buddhist-era `dd/mm/yyyy+543` (`13/10/2569`). Follow whatever an existing
  document already uses.
- **Thai prose.** Headings and fixed labels stay Thai as in the skeleton. Field names, types, commands and
  JSON stay as they are. For paragraphs of Thai, use a Thai-writing skill such as `kien-thai` if one is
  installed. Keep technical terms that practitioners say in English (`deploy`, `schema`, `endpoint`).
- **English prose goes through `humanizer`.** Before building, run every English paragraph (summaries,
  explanations, FAQ answers, changelog entries) through the `humanizer` skill if it is installed. It strips
  AI tells without changing facts. Skip tables, code, field names and fixed labels. Thai stays with
  `kien-thai`.
- **Each `#` and `##` heading starts a new page** in the PDF and the DOCX. A `##` placed directly under
  its `#` stays on that page. The title block is a cover page, centered both ways. Front matter
  `cover: false` puts it at the top of page 1 instead, for short forms such as minutes and timesheets. Use `###` for anything
  that should not start a page; a `<div class="pagebreak"></div>` forces a break anywhere else (HTML/PDF
  only). A layout stylesheet can turn a break off, as `release-docs` does for its ticket blocks.
- **Commands get the full width.** A command longer than a few words goes in its own code block, never in a
  table cell, where it breaks mid-word and cannot be copied. Use tables for short facts. Set the column
  widths with the separator dashes (`|-|------|---|`): equal dashes give a `#` column as much room as the
  text. Do not fix a crowded table with `word-break: break-all`.
- **PDF is the default output.** Build the DOCX only when the user asks for Word or an editable copy.
- **Never hand-edit the output.** Fix the Markdown (or the theme) and rebuild.

## Build

```bash
uv run scripts/build_doc.py doc.md                         # -> "doc - Update <ddmmyyyy>.pdf"
uv run scripts/build_doc.py doc.md --formats pdf,docx      # add the DOCX, only when asked
uv run scripts/build_doc.py doc.md --prefix ACME --out dist --formats html,pdf,docx
uv run scripts/build_doc.py doc.md --no-date               # -> "doc.pdf"
uv run scripts/build_doc.py doc.md --version v2.0          # a versioned document; overrides front-matter `version`
uv run scripts/build_doc.py --selftest                     # version and file-name checks, no pandoc needed
uv run scripts/build_doc.py doc.md --css layout.css        # a layout stylesheet after the theme (HTML/PDF), e.g. software-engineer/release-docs
```

Needs `pandoc` on PATH. The PDF needs Chromium for playwright once:
`uv run --with playwright playwright install chromium`. Run the script from this skill's folder or give its
full path; it finds `assets/theme.css` relative to itself.
The source, `--out` and every `--css` must sit under the working directory or the installed skills
folder. Anything else is refused, so `cd` into the project before building.

The Markdown is pandoc Markdown:
- Front matter sets `title`, `subtitle`, `author` and `date`, plus `version` (`vN.n`) and `cover: false` when needed.
- Pipe tables take their column widths from the separator dashes.
- A table with an empty header row becomes a key/value table, with the key column shaded.
- `![caption](img.png)` gives a captioned figure.
- A first cell that starts with `[+]`, `[~]` or `[-]` marks the row as added, edited or removed.

`references/example.md` exercises all of it. Build it once to check the setup. The build it should
match, with pages and checks, is in [`examples/api-spec/`](examples/api-spec/README.md).

File names follow `[<PREFIX>_]<name>[ <vN.n>] - Update <ddmmyyyy>.<ext>`, so a folder groups documents by
topic. A rebuild on the same day replaces the file, so use a new source name when the user still needs the old one.

## Theme

`assets/theme.css` is the only place fonts, sizes and colors are defined. The builder reads its tokens for the
DOCX and applies the stylesheet to the HTML/PDF. `references/theme.md` explains each token.
To re-brand, edit the tokens and keep the rule that color carries meaning (pass/fail, change state) and
nothing else.

## Check before handing over

1. Open the PDF (and the DOCX when one was built). Check that the cover is centered and alone on its page, that each `#` and `##` starts its page, that
   headings, tables and code blocks look the same in both, that header rows repeat across pages, and that
   no row is cut in half.
2. Re-read the result and issue tables against the evidence: every result row should trace to something
   the reader can see.
3. For an outside reader, search the Markdown for internal paths, hostnames, config labels and handles
   before sending.
