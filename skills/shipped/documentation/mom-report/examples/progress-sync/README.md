# Example: progress meeting minutes v1.1

[`references/mom-template.md`](../../references/mom-template.md) built through doc-style, plus
`--formats pdf,docx`. Every name is a marker from
[thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).

```bash
uv run ../../../doc-style/scripts/build_doc.py ../../references/mom-template.md --out . --no-date --formats pdf,docx
```

| Page 1 | Page 2 | Page 3 | Page 4 |
|---|---|---|---|
| <img src="page-1.png" alt="Minute of Meeting title, header table, revision history with a v1.1 correction, overview"> | <img src="page-2.png" alt="1. Core Milestones table"> | <img src="page-3.png" alt="2. Action Items, one table with a workstream column and a corrected row"> | <img src="page-4.png" alt="3. Key Insights quote and the closing note"> |

What was checked on this build:

- No `**` or `__` in the source (`grep -nE '\*\*|__'` prints nothing).
- Page 1 holds the header, the revision table and the overview. Each numbered `#` section starts a page.
- The corrected action item carries `[~]` and shows yellow, which matches the v1.1 revision row.
- An item with no owner shows `-` rather than a guessed name.
- Every table ends at the right margin (x = 539.2 pt), and the DOCX tables are full width.

Files: [`mom-template v1.1.pdf`](mom-template%20v1.1.pdf), [`mom-template v1.1.docx`](mom-template%20v1.1.docx).
