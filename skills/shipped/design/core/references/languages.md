# Two languages: English and Thai

A new product that people see is designed in **English and Thai from the first screen**, English as the
default. One language can be dropped later in an hour; adding the second to a finished product means
touching every screen. The code side (URLs, catalogs, formats) is software-engineer's
[`i18n`](../../../software-engineer/i18n/SKILL.md).

Skip it when the user names one language, the product already exists in one, or nobody outside the team
sees it (a script, an internal report).

## The switcher

- **Both options visible**, in the header on every page, signed in or not. Two languages don't need a
  menu: a small pair, the current one marked. On a phone it stays in the header, or first in the menu.
- **Each language in its own name**: `English`, `ไทย`. Where space is tight, `EN / TH`, with the full
  name as the accessible name (`aria-label="ไทย (TH)"`).
- **No flags.** A flag is a country. A globe icon may sit beside the pair, never replace it.
- **It switches in place**: same page, same filters, same scroll position where possible, and nothing
  typed in a form is lost. Never back to the home page.
- **It is a link when the language is in the URL**, and works before any JavaScript loads. Mark the
  current one with `aria-current="true"` and give each option its own `lang`.
- **The choice sticks**, and an address someone shared beats it: opening `/th/…` shows Thai.

## Thai on the screen

| Part | Rule |
|---|---|
| Typeface | One that has Thai, chosen together with the Latin one (IBM Plex Sans Thai, Noto Sans Thai, Anuphan, Kanit for headings). A missing Thai font falls back to the system's and looks broken next to the Latin |
| Line height | 1.6 or more for body, 1.3 or more for headings. Vowels and tone marks stack above and below; a tight line or `overflow: hidden` cuts them off |
| Letter spacing | `normal` in Thai, even where the English heading is tightened. Set it under `:lang(th)` |
| Emphasis | Weight or colour. Uppercase does nothing in Thai, and most Thai faces have no true italic |
| Wrapping | Thai has no spaces between words; the browser breaks by dictionary when `lang="th"` is set. Never `word-break: break-all`. Keep a name or a product term whole with `white-space: nowrap` |
| Size | Thai often looks smaller at the same size. Compare side by side and raise it a step if it does |

## Words

Write each language for its reader; don't translate line by line. Thai copy follows the
`kien-thai` skill when it is installed: short, direct, no `ท่าน` on a button, technical words the reader uses in
English stay in English. Keep the [term list](writing.md#voice-and-tone) with both languages in one row, so
`Project` is always the same Thai word.

Size every control for the longer of the two: no fixed-width buttons, tabs or table headers.

## Check

Bench and read **both** languages, not only the default. `glance.py` counts Thai words on the English scale,
so the same budgets hold:

```bash
uv run --script scripts/glance.py --out <dir> http://localhost:3000/en http://localhost:3000/th --widths 390,820,1440
```

- [ ] Every screen and every state (empty, error, loading) exists in both, with no leftover of the other language.
- [ ] No cut tone mark, no word broken in the middle, no label wrapping in one language only.
- [ ] Someone who reads only Thai can find the switch on the English page, and the reverse.
- [ ] Dates, numbers and money read right in each ([formats](../../../software-engineer/i18n/SKILL.md#4--formats)).

Sources: [W3C on language links](https://www.w3.org/International/questions/qa-site-conneg),
[W3C Thai gap analysis](https://www.w3.org/TR/thai-gap/),
[Website Spec, language switcher](https://specification.website/spec/i18n/language-switcher/).
