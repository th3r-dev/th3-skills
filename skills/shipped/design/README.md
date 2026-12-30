<p align="center"><img src="assets/hero.svg" width="100%" alt="design: Design from references, scored by a critic. Four sub-skills: core, flow, banner-design, ref-library."></p>

# design

Design toolkit, one skill with sub-skills. It covers a whole product: decisions, user flow, look and ready-made parts, brand and
cover page ([how](core/references/product-design.md)), and single screens, flows and banners.

| Sub-skill | What it does |
|---|---|
| [`core`](core/SKILL.md) | The principles the others share: composition, interface writing, a quality baseline, a taste pass, a reference-first cook loop scored by a fresh critic, and a picture-to-3D cutaway method |
| [`flow`](flow/README.md) | Real screens into Figma with their flowchart beside them, bound to the file's variables and text styles, through a containerized Figma MCP bridge |
| [`banner-design`](banner-design/SKILL.md) | Banners with the brand on one side and four steps of what the product does: exact platform sizes, 22 art directions, an SVG build and a bench (crop, contrast, phone width, file size) |
| [`ref-library`](ref-library/SKILL.md) | References to design from: 134 brand DESIGN.md files ([awesome-design-md](https://github.com/VoltAgent/awesome-design-md)) and the [taste-skill](https://github.com/Leonxlnx/taste-skill) art-direction kit, both MIT, fetched on demand at a pinned version and checked by hash |

The agent's instructions are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill design
```

Merges the former top-level `design-core` and `design-flow` skills; their sub-skill names stay `design-core` and `design-flow`. Game thumbnails moved to th3 Game Studio's [`thumbnail-keyart`](https://github.com/th3r-dev/th3-game-studio/blob/main/.claude/skills/game-dev/thumbnail-keyart/SKILL.md) in 5.0.3.
