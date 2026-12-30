# Design system first, picked by the user

Two bench builds had good art and controls the owner called ugly: a wood-grain header, buttons shaped like the blade of a
flax knife. Each choice had a "reason from the product". None came from a reference, and nobody asked the owner. So a page
with open style choices goes through four steps before the first screen. A product that already has its system skips to step 4.

## A small tool takes the short way

A tool is where people come to do a job: records, forms, lists, settings, an internal admin. Nothing in it is sold or shown off.
Write `kind: tool` and do less of the same four steps:

| Step | A page with something to show | A small tool |
|---|---|---|
| References | 9–12, with the search in [reference-first.md](reference-first.md#search-away-from-the-default) | 3 to 5 good tools for the same kind of work, no search log |
| Directions | three, on the motion board too | two, still, each with the busiest list and the longest form |
| Nobody to ask | the quietest of the three | one direction, the quietest, `approved: assumed` |
| Motion rows | load, hover, go, reduced | hover, go, reduced |

The user still picks, every token, component and motion row still cites a reference, and `system.py` still has to pass. When the tool
has a public front page, that page takes the long way.

## 1. References you can open again

Each reference decides something, or it goes. Use 9–12, found by
[searching away from the default](reference-first.md#search-away-from-the-default): live sites for layout and header, one or two
brand systems from [ref-library](../../ref-library/SKILL.md) for numbers, and at least two for how the subject moves.

- Capture it and **look at the capture**. A loading screen, a cookie wall or a 403 is not a reference.
- Measure the parts you take: header height and ground, link size, headline size and weight, button height and corner.
- Write it down: address, date, file hash, what it decides. The picture stays out of a public repo; the address and the hash
  let anyone get it again.

## 2. Three directions, as working parts

One page, three tabs, the same content in each: header, first screen, the main list, button in every state, field with an
error, a state switch, colours with contrast, type. English and Thai, desktop and phone, two or three colour schemes per
direction, and the references under it. Start from [`examples/direction-board/`](../examples/direction-board/index.html).

- **It moves.** Each direction runs its own opening, hover and page change, with a replay button: [`examples/motion-board/`](../examples/motion-board/index.html)
  has four, one of them the usual one. A still board gets a still site.
- The directions differ in kind (a quiet grid, a loud stage, an editorial list), not in shade.
- Each must work for the hardest screen too: the dense admin list and the long form.
- **The theme lives in the pictures and the words.** Header, buttons, fields and switches stay plain and familiar: even
  corners, flat ground, plain words. No texture, object shape or pun in a control.

## 3. The user picks

Open the board, then ask in one message: direction, colours, kind of pictures, how it moves. Recommend one and say why. A mix ("A's
layout in B's yellow") is a normal answer: add it to the board and show it.

**This is the one design question an autonomous run may ask**, so it comes before the run: [`plans`](../../../plans/SKILL.md)
asks it ahead of the build, and [`persist`](../../../agent-kit/persist/SKILL.md) starts after the answer. If nobody can answer,
take the quietest direction, write `approved: assumed`, and put that first in the hand-over.

## 4. Freeze it, then build

Write `design/system.toon`, and the tokens as CSS variables. Screens use only those.

```
approved: user 2026-12-20, direction A in yellow and black
css: public/tokens.css
category: portfolio, designer
subjects[10]{kind,thing,fact}:
  screen,the browser window,every project runs in one
  tool,the keyboard,the work is typed
  paper,the sketchbook,projects start there
  room,the desk,one person works at it
  machine,the bus destination roll,one project is a bus map
  place,the ferry pier,one project is a ferry board
  routine,reading the tide before leaving,one project is a tide table
  weather,the monsoon flood line,the tide table is read most then
  sound,the ticket punch,the bus map replaced paper tickets
  person,the pier master calling names,the board took over that job
picked: the bus destination roll
first: the goods in a row with the subject running behind them
banned[4]{layer,usual,instead,ref}:
  look,white page with large photographs,flat colour plates on yellow,user
  emblem,a laptop or a pencil,the sign and the boat from the projects themselves,R2
  structure,"headline, card grid, about, contact",the projects first and the contact in the same view,R2
  motion,cards fade in on scroll,pictures wind past and stop,R2
searches[2]{words,where,kept}:
  destination roller blind mechanism,web,R2
  one long list with a fixed index,gallery,R1
refs[3]{id,url,taken,sha256,from,decides}:
  R1,https://example.com/work,2026-12-20,,gallery,header and grid
  R2,https://example.org,2026-12-20,,subject,how the roll stops
  user,,2026-12-20,,user,colours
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
motion[4]{when,what,ms,ref}:
  load,each picture winds past others and stops on its own,900,R2
  hover,the roll winds on to the project's name,550,R2
  go,the page winds up and the project follows,700,R2
  reduced,a fade and nothing else,250,user
```

```bash
uv run --script scripts/system.py design/system.toon public src    # from the project root
uv run --script scripts/motion.py --check --out <dir> <home page>  # once it runs
```

Write `category`, `subjects`, `banned`, `searches` and `refs` first and run `system.py design/system.toon --search`: nothing is built until
it passes. `from` is `subject` (the real thing), `gallery` (a site of another trade), `peer` (a site of the same category, one at
most) or `user` (the user named or picked it).

`system.py` fails when nobody approved it, when a token, component or motion row has no reference, when load, hover, go or
reduced has no motion row, when a pair is under its contrast, when the CSS disagrees with the file, or when a colour is
written outside the tokens. `--used <earlier system.toon>` also fails a list of references taken over from another build. A tool
writes `kind: tool` and needs only hover, go and reduced. Give `sha256` when the capture is at
`refs/<id>.png` and it is compared too.

Take the parts from the product or a maintained library and map these tokens onto its variables ([how](product-design.md#5-look-and-parts)).
Build the parts page first (every component, every state), look at it, then the screens. A new colour, corner or component
later is a change to this file, shown to the user, not a one-off in a screen.

## Check

| Id | Finding | By |
|---|---|---|
| `no-approval`, `no-ref`, `no-motion`, `no-ban`, `own-pick`, `usual-search`, `usual-refs`, `used-refs`, `low-contrast`, `token-drift`, `raw-colour` | see step 4 | `system.py` |
| `nav-texture` | The header has a picture, pattern or gradient behind its links | `glance.py` |
| `odd-corner` | A button whose corners differ | `glance.py` |
| `goods-hidden` | The first screen doesn't show what is sold or offered, or a visitor has to learn how the list works | critic |
| `ref-ignored` | A header or button that looks unlike the reference it cites | critic, reference beside build |
