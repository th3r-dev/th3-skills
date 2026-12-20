---
name: design-ref-library
description: Real design systems and an art-direction kit to design from, fetched on demand. 134 brand DESIGN.md files (colour, type, spacing, components, do's and don'ts for Linear, Stripe, Vercel, Notion, Apple and more) from awesome-design-md, and taste-skill 2.6, which deals opening layouts, type and colour and looks at the built page in five viewports. Use WHENEVER a page has open style choices and no design system of its own, the user names a brand to learn from ("like Linear", "Stripe-style pricing", "make it feel like Notion", "ขอแบบเว็บ Linear"), asks for a DESIGN.md, awesome-design-md, getdesign or taste-skill, or says a page looks plain or boring and needs a direction. Not for a product that already has its design system.
---

# Reference library

Two outside sources, used as references under [design-core](../core/SKILL.md)'s order of authority: the
product's own system wins, then design-core's rules, then these.

| Source | What it gives | Use it for |
|---|---|---|
| [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) (MIT) | One `DESIGN.md` per brand: tokens, type scale, layout, components, do's and don'ts | Exact numbers behind a look: how tight the headline is, how many surfaces, where the accent goes |
| [taste-skill](https://github.com/Leonxlnx/taste-skill) 2.6 (MIT) | Opening layouts, type and colour dealt to the brief, a page story, a browser check | A public page, portfolio or dashboard that starts from nothing |

Neither is stored here. [`scripts/refs.py`](scripts/refs.py) fetches them pinned (a commit, a release)
and checks every file's hash before it writes anything.

## Brand references

Run from the project folder; `<here>` is this skill's folder.

1. **Pick by relationship.** `uv run --script <here>/scripts/refs.py list <words>` searches name, group
   and look offline (`list dashboard dense`, `list fintech`). Take two or three that share the product's
   kind of work, and at least one from outside its category.
2. **Fetch.** `uv run --script <here>/scripts/refs.py get linear.app stripe` writes
   `refs/<slug>.DESIGN.md`. Each is 24 to 37 KB, so read the `Overview` and `Do's and Don'ts` first, then
   only the part you need (`grep -n '^## '` lists them).
3. **Take relationships, leave the identity.** One line per reference in `SHOTS.md`
   ([reference-first.md](../core/references/reference-first.md#shot-list)): "Linear: four dark surfaces one step
   apart, one accent kept for the action; not its lavender, not its typeface". Never copy a brand's
   colours, logo, typeface, copy or signature effect, and never mix two brands' tokens into one palette.
4. **Write the product's own tokens** from what you took, then build from those.

The files were read off public pages by the repo's authors and are not official. Check a number against
the live site before quoting it as the brand's.

## taste-skill

1. `uv run --script <here>/scripts/refs.py taste` prints the kit's folder (call it `<taste>`). Needs Node
   22 or newer, and Chrome or Edge for the browser check (or set `CHROME_PATH`
   to Playwright's Chromium). It makes no network calls of its own.
2. Read `<taste>/SKILL.md` and follow its **Direction** and **Build** parts for the opening and the page
   story. In short:
   ```sh
   node "<taste>/scripts/style.mjs" software "<what it is, its distinctive facts, the action>" --media ui
   node "<taste>/scripts/style.mjs" software "<same brief>" --media ui --from <id,id,id> --start --type
   node "<taste>/scripts/look.mjs" index.html --kind software
   ```
   Kinds: `site`, `product`, `place`, `portfolio`, `software` (a marketing page), `dashboard` (a tool).
   Give it public facts in English; never client names or private data.
3. Its work files go to `.taste-skill/` in the project. Keep that folder and `refs/` out of git.
4. `look.mjs` doesn't replace design-core's finish: [`glance.py`](../core/scripts/glance.py) and the
   fresh critic still decide.

Where the two disagree, design-core wins: one hard fact instead of a paragraph, Font Awesome icons, every
state designed. taste-skill asks for at least eight sections on a full site; keep only the ones that
answer a question the visitor has.

This is the release ZIP, which installs no hook. The kit's full repository adds a Stop hook; don't
install that into someone's project unless they ask.

## Without a network

Both commands stop with a message. Work from the product's own screens and
[taste.md](../core/references/taste.md), and say in the hand-over that no outside reference was used.

## Tests

`uv run --script scripts/refs.py --selftest` (offline).
