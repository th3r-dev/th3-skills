---
name: design
description: >-
  Design toolkit for a whole product, not only its screens: decisions, user flow, look and ready-made parts,
  brand, cover page. One skill with sub-skills. (1) core: shared design principles (composition, interface
  writing, quality baseline, taste pass, reference-first cook loop scored by a fresh critic, picture-to-3D
  cutaway); (2) flow: real screens captured into Figma with their flowchart beside them, bound to the file's
  variables and styles; (3) banner-design: a banner with the brand on one side and four steps of what the product
  does, built at the exact platform size, exported to PNG and benched for crop, contrast and phone width; (4)
  ref-library: 134 brand DESIGN.md files (awesome-design-md) and the taste-skill art-direction kit, fetched
  pinned and checked, as references to design from.
  Use WHENEVER the user designs or reviews a screen, page, component, flow or UI copy ("review this design",
  "looks generic", "looks AI-made", "หลักการออกแบบ", "ตรวจงานดีไซน์"), designs from references or Inspo /
  Awwwards, wants a cook loop or three variants, a cutaway / exploded view of a picture, shares a
  figma.com/design URL to add or check flows ("flowchart next to the screen", "ออกแบบหน้าพร้อม flow"), or
  wants a banner, cover, header, social preview, README hero or ad ("ทำแบนเนอร์", "GitHub social preview",
  "X header"), turns a poc into a real product, rebrands one or needs a cover page ("make it a real product",
  "rebrand", "landing page", "ทำให้เป็นของจริง"), or names a brand or kit to learn from ("like Linear", "Stripe-style", "DESIGN.md", "taste-skill").
  Game thumbnails live in th3 Game Studio's game-dev skill. Read the sub-skill's SKILL.md before acting.
---

# design: sub-skills

| When the work is… | Read | Scripts |
|---|---|---|
| a poc or working app that has to become a product, a rebrand, a cover or landing page, "design the whole thing". A poc gets [system design](../software-engineer/system-design/SKILL.md) first | [`core/references/product-design.md`](core/references/product-design.md) | `core/scripts/verify_design.py --product` |
| build a page, screen or component from a short prompt ("create a login page", "make a settings screen", "ทำหน้า login") | [`core/SKILL.md`](core/SKILL.md#build-from-a-short-prompt) | `core/scripts/inventory.py` (what the project has), `core/scripts/glance.py` (page bench), `core/scripts/seed.py` |
| "review this design", "looks generic", design principles, UI copy, reference-first variants, a cook loop, a cutaway | [`core/SKILL.md`](core/SKILL.md) | `core/cutaway/check_page.mjs`, `core/assets/hero.py` |
| a figma.com/design URL, "flow beside the screen", capture a page into Figma, screens lacking a flow | [`flow/SKILL.md`](flow/SKILL.md) + [`flow/README.md`](flow/README.md) Part 3 | `flow/scripts/*.py` (bridge, capture, flow_review) |
| a banner, cover, header, social preview, hero image, ad, "which size for X" | [`banner-design/SKILL.md`](banner-design/SKILL.md) | `banner-design/scripts/banner.py` (spec → SVG), `banner-design/scripts/bench.py` (export + checks), `banner-design/scripts/review.ts` (Bun review board: plan → artwork → reference → final) |
| "like Linear / Stripe / Notion", a DESIGN.md to learn from, taste-skill, a page that looks plain and has no system of its own | [`ref-library/SKILL.md`](ref-library/SKILL.md) | `ref-library/scripts/refs.py` (`list`, `get`, `taste`) |

They chain: `core` sets the rules and the review table; `ref-library` feeds its reference step; `flow` and
`banner-design` apply them, and their checks feed the same score. A game's thumbnail or key art is
[`thumbnail-keyart`](https://github.com/th3r-dev/th3-game-studio/blob/main/.claude/skills/game-dev/thumbnail-keyart/SKILL.md) in th3 Game Studio. A Roblox game's interface applies them through [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio)'s game-dev skill's
`design-ui` (when that skill is installed).

## Rules every sub-skill keeps

- **Inventory before any pixel.** In an existing project, run `core/scripts/inventory.py` first (and
  the three-agent swarm in [workflow.md § 2](core/references/workflow.md#2-inventory) on a large
  one). A redesign starts from the project's own wrapper, theme, tokens and sibling screens; a
  variant that ignores them is not a variant.
- **The product's own system first.** Its components, tokens, fonts, brand and terms win over any
  default here. Report gaps instead of restyling over them.
- **Ready-made parts before hand-made ones.** With no system of its own, a product takes a maintained component library and
  gives it the approved look ([how](core/references/product-design.md#5-look-and-parts)). Hand-made parts are listed with a reason.
- **See first.** A glance shows what it is, its state and the next press, before any word is read;
  words are the fewest that picture can't carry. Checked by core's `glance.py` and a blurred-text critic.
- **A check the author didn't run decides when it's done:** core's `glance.py` page bench plus a
  fresh-context critic, flow's `flow_review.py`, banner-design's `bench.py`. Every built page or screen is benched, even a one-line request; a build handed over
  without its bench table is not done.
- **Reports stay local.** A design report or presentation is an HTML page in the project that opens from disk. Nothing is uploaded
  unless the user asks ([how](core/references/product-design.md#7-and-8-build-test-report)).
- **No real client data** in any example, commit or public artifact; mock labels only.
