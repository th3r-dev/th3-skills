# Example: API spec v1.1

[`references/example.md`](../../references/example.md) built as a versioned document, plus `--formats pdf,docx`.
It exercises the whole skill: the cover page, a revision table with a `[~]` row, the change legend, a
key/value table, added and removed rows, code blocks and a result table with no evidence yet.

```bash
uv run ../../scripts/build_doc.py ../../references/example.md --out . --no-date --formats pdf,docx
```

| Page 1 | Page 2 | Page 3 | Page 4 | Page 5 | Page 6 |
|---|---|---|---|---|---|
| <img src="page-1.png" alt="Cover page: title, subtitle, author and date centered both ways"> | <img src="page-2.png" alt="Revision history v1.0 and v1.1, change legend"> | <img src="page-3.png" alt="# API section with the key/value service table"> | <img src="page-4.png" alt="## Request format on its own page"> | <img src="page-5.png" alt="## Response format with an added and a struck-through removed row"> | <img src="page-6.png" alt="# Test results, one row with no evidence yet"> |

What was checked on this build:

- The file name carries the front-matter version: `example v1.1.pdf`, `example v1.1.docx`.
- The PDF has 6 pages. Page 1 is the cover, page 2 the revision history, and each `#` and `##` starts its own page.
- Every table ends at the right margin (x = 539.2 pt on every page) and the DOCX tables are full width
  (`tblW` 5000 pct).
- In the DOCX, Heading 1 and Heading 2 carry page-break-before from their styles.

Files: [`example v1.1.pdf`](example%20v1.1.pdf), [`example v1.1.docx`](example%20v1.1.docx).
