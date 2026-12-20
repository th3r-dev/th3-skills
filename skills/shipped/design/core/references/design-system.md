# Design system first, picked by the user

Two bench builds had good art and controls the owner called ugly: a wood-grain header, buttons shaped like the blade of a
flax knife. Each choice had a "reason from the product". None came from a reference, and nobody asked the owner. So a page
with open style choices goes through four steps before the first screen. A product that already has its system skips to step 4.

## 1. References you can open again

Each reference decides something, or it goes. Use 5–8: live sites for layout and header, one or two brand systems from
[ref-library](../../ref-library/SKILL.md) for numbers.

- Capture it and **look at the capture**. A loading screen, a cookie wall or a 403 is not a reference.
- Measure the parts you take: header height and ground, link size, headline size and weight, button height and corner.
- Write it down: address, date, file hash, what it decides. The picture stays out of a public repo; the address and the hash
  let anyone get it again.

## 2. Three directions, as working parts

One page, three tabs, the same content in each: header, first screen, the main list, button in every state, field with an
error, a state switch, colours with contrast, type. English and Thai, desktop and phone, two or three colour schemes per
direction, and the references under it. Start from [`examples/direction-board/`](../examples/direction-board/index.html).

- The directions differ in kind (a quiet grid, a loud stage, an editorial list), not in shade.
- Each must work for the hardest screen too: the dense admin list and the long form.
- **The theme lives in the pictures and the words.** Header, buttons, fields and switches stay plain and familiar: even
  corners, flat ground, plain words. No texture, object shape or pun in a control.

## 3. The user picks

Open the board, then ask in one message: direction, colours, kind of pictures. Recommend one and say why. A mix ("A's
layout in B's yellow") is a normal answer: add it to the board and show it.

**This is the one design question an autonomous run may ask**, so it comes before the run: [`plans`](../../../plans/SKILL.md)
asks it ahead of the build, and [`persist`](../../../agent-kit/persist/SKILL.md) starts after the answer. If nobody can answer,
take the quietest direction, write `approved: assumed`, and put that first in the hand-over.

## 4. Freeze it, then build

Write `design/system.toon`, and the tokens as CSS variables. Screens use only those.

```
approved: user 2026-12-20, direction A in yellow and black
css: public/tokens.css
refs[3]{id,url,taken,sha256,decides}:
  R1,https://example.com/work,2026-12-20,,header and grid
  R2,https://example.org,2026-12-20,,two-tone headline
  user,,2026-12-20,,colours
tokens[4]{name,value,role,ref}:
  bg,#ffd94d,page,user
  ink,#1a1503,text,user
  act,#1a1503,main action,user
  on,#ffffff,text on the action,user
pairs[2]{text,ground,min}:
  ink,bg,4.5
  on,act,4.5
components[3]{name,form,states,ref}:
  header,72 px on the page ground: name left and links right,default|current,R1
  button,44 px high with 10 px corners,rest|hover|focus|press|busy|done,R1
  link,underlined text,rest|hover|focus,R2
```

```bash
uv run --script scripts/system.py design/system.toon public src    # from the project root
```

It fails when nobody approved it, when a token or component has no reference, when a pair is under its contrast, when the
CSS disagrees with the file, or when a colour is written outside the tokens. Give `sha256` when the capture is at
`refs/<id>.png` and it is compared too.

Build the parts page first (every component, every state), look at it, then the screens. A new colour, corner or component
later is a change to this file, shown to the user, not a one-off in a screen.

## Check

| Id | Finding | By |
|---|---|---|
| `no-approval`, `no-ref`, `low-contrast`, `token-drift`, `raw-colour` | see step 4 | `system.py` |
| `nav-texture` | The header has a picture, pattern or gradient behind its links | `glance.py` |
| `odd-corner` | A button whose corners differ | `glance.py` |
| `ref-ignored` | A header or button that looks unlike the reference it cites | critic, reference beside build |
