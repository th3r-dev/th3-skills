---
name: software-engineer-i18n
description: >-
  Language switching in a product, English and Thai from the first commit with English as the default:
  where the language comes from (URL, saved choice, browser, default), one message catalog per language,
  translated content in the database, dates, numbers, money and sorting per language, emails and API errors,
  and check_locales.py, which fails on a missing, empty, untranslated or mismatched message. Use WHENEVER
  the work starts a site, app or page that people outside the team will see, or is "add Thai", "add
  English", "two languages", "EN / TH", "language switcher", "i18n", "localization", "translate the UI",
  "hreflang", "Buddhist year", "พ.ศ.", "ทำสองภาษา", "เปลี่ยนภาษา", "สลับภาษา", "แปลหน้าเว็บ".
---

# i18n: English and Thai

**Default: a new product with screens ships in `en` and `th`, `en` first.** Skip it when the user names one
language, or the product already exists in one: then say what adding the second would touch and leave it.
How it looks (the switcher, Thai type) is design-core's
[languages.md](../../design/core/references/languages.md). The project's own i18n library and layout win over
everything here.

## 1 · Which language a request gets

```mermaid
flowchart TD
  A[request] --> B{language in the URL?}
  B -- yes --> U[use it, save it as the choice]
  B -- no --> C{saved choice? account, then cookie}
  C -- yes --> S[use it]
  C -- no --> D{Accept-Language has en or th?}
  D -- yes --> N[use the better match]
  D -- no --> E[en]
```

| Product | Language lives in | Why |
|---|---|---|
| Public pages | the URL: `/en/…` and `/th/…` | Google recommends a URL per language over cookies; a shared link keeps its language |
| A tool behind a login | the account setting, a cookie before sign-in | nobody shares or searches these URLs |

- **Only `/` negotiates.** It redirects by the flowchart. Never redirect from one language's page to
  the other: the visitor and the search engine can no longer open it.
- Every public page lists both versions and the fallback, on both pages:
  `<link rel="alternate" hreflang="en|th|x-default" href="…">`, `x-default` pointing at `en`.
- The server sets `<html lang>` on the first response, so the page never flashes the wrong language. A
  negotiated response sends `Vary: Accept-Language, Cookie`, or a cache serves one visitor's language to all.
- The switch keeps path, query and hash. A language code from the URL or cookie is matched against the
  list, never used to build a file path.

## 2 · Messages

- One catalog per language: `locales/en.json`, `locales/th.json`. The list of languages is one constant; a
  third language is a new file and a new entry.
- **Keys name the place and the meaning** (`board.task.add`), not the English text, so fixing a typo
  doesn't break Thai.
- **Whole sentences with named values**: `"Due {date}"`. Never join pieces; the word order differs.
- Plurals go through the library's plural form. English has `one` and `other`; Thai has only `other`.
- Everything a person reads goes through it: titles, `alt`, `aria-label`, placeholders, validation, empty
  states, the page `<title>` and description, emails, PDF exports.
- Use the library the framework already has or recommends. A small site needs no library: a lookup with a
  fallback to `en`, and `Intl`.
- A missing Thai message falls back to English, marked `lang="en"`, and never shows the raw key.

## 3 · Content, API and email

- **Content people write** (a project's title, a post) is stored per language, `title_en` / `title_th` or a
  translation table. English is required and Thai optional; the form shows which one is missing.
- **An API returns a code and its values**, `{"code": "task.due_past", "date": "…"}`, and the client
  words it. Logs stay in English.
- **Email and notifications use the recipient's saved language**, not the sender's request.
- **Search**: Thai has no spaces, so word-based full-text search finds little. Use substring or
  trigram matching, or split with `Intl.Segmenter("th", {granularity: "word"})` before indexing.

## 4 · Formats

Store dates in UTC ISO 8601 and money as an integer of the smallest unit; format only on screen, with `Intl`
and the language, never by hand.

| | `en-GB` | `th-TH` | `th-TH-u-ca-gregory` |
|---|---|---|---|
| Date | 20 Dec 2026 | 20 ธ.ค. 2569 | 20 ธ.ค. 2026 |
| Money | THB 1,234.50 | ฿1,234.50 | ฿1,234.50 |

- **`th-TH` gives the Buddhist year.** That is right for Thai official and general use. Pick one per product
  and write it down; a product that compares dates across languages often wants `-u-ca-gregory`.
  A date input and an export always say which year they hold.
- Pass `timeZone: "Asia/Bangkok"` when the date means a Thai day. The server runs in UTC.
- Sort Thai with `Intl.Collator("th")`: a plain sort puts ไก่ after ส้ม.

## 5 · Proof

```bash
uv run --script <this skill>/scripts/check_locales.py locales --same 'brand.*'
```

It fails on a key one language lacks, an empty message, a placeholder that differs, a message left in the
other language, and Thai text in `en`. `--same` lists messages that are meant to be equal. Run it in CI.

Add these cases to `flow.md` and run each on the real app:

| Case | Expected |
|---|---|
| `/` with a Thai browser, an English one, a French one | `/th`, `/en`, `/en` |
| Saved choice `en`, then open a `/th/…` link | Thai |
| Switch on a filtered list, and halfway through a form | same page and filters, typed text kept |
| Reload, sign out, sign in on another device | the choice holds |
| An error from the server, an empty list, an email | in the reader's language |
| An unknown language in the URL (`/xx/…`) | 404, not a crash or a silent `en` |
| Content with no Thai version | English shown and marked `lang="en"` |

UI tests find elements by their test id ([testable elements](../qa/test-design/references/testable-elements.md)),
never by translated text, and run the main path once per
language.

Sources: [Google, multilingual sites](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites),
[Google, localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions),
[W3C, content negotiation](https://www.w3.org/International/questions/qa-site-conneg). The format table was read
from Node 24's `Intl`.
