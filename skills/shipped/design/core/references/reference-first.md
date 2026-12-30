# Reference first

Words lose spacing, proportion and type. Pictures don't. Before designing anything with open
style choices, collect references and let them carry the look; the prompt only says what to
build. Adapted from [Leonxlnx/cook](https://github.com/Leonxlnx/cook) (MIT) and the reference
tools below.

The product's own screens are always the first reference. Outside ones fill only what the
product's system leaves open (see the order of authority in [SKILL.md](../SKILL.md)).

## How many, and what

- **9 to 12 references** for a new page or a redesign; 3 to 5 for one component or state, or for a
  [small tool](design-system.md#a-small-tool-takes-the-short-way).
- Mix whole pages (layout, rhythm) with crops of single parts (a nav, a pricing table, a form).
- Match the kind of work ([taste.md](taste.md#1-classify-the-work-first)): an admin tool takes
  references from good tools, not from award-winning landing pages.
- At least two of them for **how it moves**, filmed, never judged from a still:
  `uv run --script scripts/motion.py --out <dir> <url> …` films load, hover and scroll and presses nothing.

Number them in the work folder: `refs/R01.png`, `R02` … for stills, `refs/V01-load.png` … for film strips.

## Search away from the default

A search made of the obvious words returns the obvious sites, and the build copies the average. So
[off-default.md](off-default.md) comes **before** the search, not after it:

1. **Name the default and ban it, in four layers**, as `banned` rows in `design/system.toon`, before the first search:
   - **look**: colours, ground, type and the hero picture everyone uses;
   - **emblem**: the object that stands for the trade (a tooth for a dentist, a globe for a translator). Drawn, counted or
     scattered, it is still the emblem, and so is the second one that comes to mind;
   - **structure**: the first screen and the order of the sections. "Headline and button on the left, a picture on the right,
     items, opening hours" is the default page whatever the art. The **list of things to buy, book or compare is not banned**:
     it stays familiar, as rows or a grid with picture, name, price and button;
   - **motion**: what usually moves.
   Each row says what comes instead, and which reference it came from once there is one.
2. **Let chance pick the subject.** Asked for an unusual idea, the same model gives the same one every time: four of five
   builds from one prompt came back with the same second choice. So write ten real things around the product as `subjects`
   rows, in the order they come to mind, each of another kind (tool, machine, material, paper, room, place, routine, person,
   sound, weather, season, waste, neighbour) and with the fact that ties it to the product. `system.py design/system.toon
   --pick` strikes off the first four and draws one of the rest, and with it the form of the first
   screen. Copy both lines (`picked:`, `first:`) as they are. After the first four, at most two rows may be the trade's own
   work (tool, machine, material, waste, paper): those draws all end in the same picture. Draw again once, and only when the
   subject can't be tied to what the visitor came to do; say so in the hand-over. When the user already picked the idea and
   the layout, write `picked: user`: chance never overrules them. `scripts/seed.py visual` then gives the finish: keep the
   axis that fits.
   - **Chance leads the picture, the colour and the motion. It never leads the shopping.** The first screen shows the real
     goods (the bag, the bowl, the repaired bike), large enough to name within three seconds, with one price or the main
     button beside them. The goods themselves are not the banned emblem; a loose symbol of the trade is. An owner called a
     page that opened on a contour map, with no product in sight, too strange for a shop.
3. **Search the subject, not the category.** Ask how the picked thing looks, is laid out and moves, then the same for the
   two or three nearest to it on the list, never for one of the first four. For a bus map, a ferry board and a tide table: the roller blind of a bus sign, lift-the-flap books, the pulleys
   of a tide machine. Not "portfolio animation".
   - **Galleries are for form, never for the trade.** Search Inspo and Awwwards for the structure you are after ("one long
     list with a fixed index"), without the category's words: they return the same few sites to everyone. `recommend` gets
     the form as its brief, not the product.
   - At most one reference is a site of the same category. At least half come from the subject, outside web galleries.
   - The new structure comes from a reference too, not only the picture.
4. **Start again for every project and every new round.** References from an earlier build are used up: an address counts again
   only if the user names it. `system.py --used <earlier system.toon>` fails a list that repeats more than a third
   (copy the earlier file into the project folder first; it reads nothing outside).
5. Add a `searches` row right after each search: the words copied from the call, where, what was kept, or `none`. Every search
   gets a row, none is reworded or added later: `system.py` reads the rows, not the log, so a tidied list hides a usual search. Then `system.py design/system.toon
   --search` must pass before anything is built; a source that failed is replaced by another search, not written off. An approved design doesn't end the research: whatever it leaves
   open (motion, pictures, an empty state) still gets its own.

## Sources

| Source | Use for | Setup |
|---|---|---|
| The product itself | Sibling screens, its components and tokens | Figma file, the live app, `design-flow` captures |
| [Inspo MCP](https://github.com/Nutlope/inspo) | ~830 production sites, desktop + mobile, with palette, type ramp and a DESIGN.md per site | `claude mcp add --transport http inspo https://inspomcp.dev/api/mcp` |
| [Awwwards MCP](https://github.com/INSANE0777/Awwwards-mcp) | Award-winning sites, design DNA, motion and section analysis of any URL | `claude mcp add awwwards -- npx -y awwwards-mcp` |
| [incsact](https://github.com/th3r-dev/incsact) | Web search, page text and `og:image` URLs for banners and references outside the archives | [agent-kit: Web research](../../../agent-kit/SKILL.md#web-research-incsact) |
| [ref-library](../../ref-library/SKILL.md) | A brand's tokens and rules as a DESIGN.md (134 brands), taste-skill's layouts for a page that starts from nothing | none: `refs.py list`, `get`, `taste` |
| Browser | Screenshots and recordings of any URL the user names | Claude in Chrome, or Playwright (`~/.venvs/diagram-design`) |
| Dribbble, Mobbin, the user's own picks | Single patterns | Screenshots dropped into `refs/` |

Useful calls:

- **Inspo:** `recommend(brief)` with the form as the brief, never the trade. Then `search_screens`,
  `find_reference_components`, `get_design_system` for the palette, type and spacing of a pick.
- **Awwwards:** `search_sites` → `get_site_details` (design DNA) → `create_design_brief` for 2–5
  picks. For a site's motion: `record_site_motion`, `analyze_scroll_map`, `analyze_hover_census`.
  `analyze_page_structure` maps sections. The browser tools need Playwright installed beside it;
  plain `npx` gives only the catalogue tools.

## Shot list

Write `SHOTS.md` beside the references, one line each: what to take from it and what to leave.

```text
R01  hero: the type scale and the left-aligned headline; not its dark ground
R02  pricing: three tiers in one row, the middle one marked by border only
V01  nav: 200 ms fade + 8 px slide on open; not the cursor trail
```

The lines become `refs` rows in `design/system.toon` ([design-system.md](design-system.md)): address, date and what it decides.
A capture that shows a loading screen or an error is dropped.

Take from many references, never one element 1:1. A reference's code, copy, photographs or
signature effect is never copied.

## The prompt

Short. The references do the describing.

```text
Build <what> for <who>. Main action: <action>.
References: refs/R01–R12, notes in SHOTS.md. Match their spacing, type and composition,
in this product's own identity. Product tokens and components first.
```

## Privacy

References are third-party work: keep them in the work folder, credit the source if one is
shown publicly, and don't commit them to a public repo. Never send the user's private screens
to an outside reference service.
