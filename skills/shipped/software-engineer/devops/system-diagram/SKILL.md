---
name: devops-system-diagram
description: >-
  Decide what goes on a system / architecture / deployment diagram and lay it out so a stranger
  reads it in one pass: facts from one source file, one view per question (context, container,
  deployment, network), minimal nodes, bundled edges, zero crossings, a legend only for what is
  drawn, printed on one ISO A-size page and checked before anyone sees it. Renders with
  diagram-design (HTML / SVG / PNG / PDF from code) or hands a draw.io board to network-diagram.
  References are researched from public, real-world infrastructure (C4, cloud provider icon
  guides, reference architectures, graph-drawing studies). Use WHENEVER the work is "draw the
  system diagram", "architecture diagram", "deployment diagram", "what should the diagram show",
  "too many lines / crossings", "make the diagram readable", "print it on A2 / A3", "add X to the
  diagram", "วาด diagram ระบบ", "แผนภาพระบบ", "diagram อ่านยาก".
---

# devops-system-diagram

**In** a system to draw (or a diagram to fix) · **Out** one rendered view per question, checked with
`scripts/check_diagram.py`, looked at, plus a short report of what was left out and why.

This sub-skill owns *what* is on the page and *where*. The default look is the **house style**: an
A2 draw.io board written from code with [`scripts/drawio_kit.py`](scripts/drawio_kit.py), exported with
network-diagram's `drawio_board.py`, so the team can open and edit the result.

| The diagram is | Render with |
|---|---|
| a system / deployment / network board (default) | `drawio_kit.py` in a small `build.py` per system, then `drawio_board.py export --name "{title} {version}"` |
| a version of an existing team board | [`../network-diagram/SKILL.md`](../network-diagram/SKILL.md): `drawio_board.py clone` / `export` |
| a slide- or doc-sized overview (≤ 9 nodes) | the `diagram-design` skill (HTML / SVG / PNG) |

### House style

- Page: A2 landscape, 2336 × 1654 px, white, Helvetica, no grid.
- Header: title ending in `System Diagram`, bold 35 px, underlined, centred; under it
  `Version x.y.z Update dd/mm/yyyy`, 18 px, underlined, `#000033`. `drawio_board.py` finds boards by it.
- Boundary: one grey dashed box per host / account, a coloured bar on top with the address line
  (`IP · Hostname · OS`), firewall icon and its one-line rule on the right.
- Groups: dashed boxes, green `#00CC66` for workloads / clusters, grey `#999999` for host or edge
  services; group title bold, moved left or right so no edge runs through it.
- Nodes: white rounded box, bold name (20 px top level, 15 px inside a namespace), then one line
  per fact at 13 px: `Hostname:`, `IP:`, `Port:`, `NodePort:`, `PVC:`, `Route:`, `Binding:`.
- Edges: orthogonal, 1 px black, classic arrowhead, label on white beside the line (`443`,
  `6443 deploy`). Several edges to one row share a trunk (bus) instead of crossing.
- Actors on the left with a draw.io actor / server icon, outside services on the right.
- A slot for growth is a dashed node (`+ demo`, `+ role`).

[`references/examples/th3r-workspace/`](references/examples/th3r-workspace/) is a worked board:
`build.py` → `.drawio` → PDF / PNG.

Never hand-edit a generated SVG or HTML: change the source, re-run, look.

## 1. Facts first

Keep one facts file per system (`docs/<system>-stack.md` or similar) and draw only what it names:
hosts, services, ports, external parties, who uses it. A component that is not in the facts file
does not go on the diagram; a fact that is ambiguous gets a question in the report, not a guess.
Read the project's own `docs/`, `changes/` and `incidents/` before any generic pattern from
[`references/reference-architectures.md`](references/reference-architectures.md), which exists to
spot what is *missing* from the facts (DNS, backup, CI/CD, observability), never to invent it.

## 2. One view per question

Pick the view from the question the reader brings ([`references/notation.md`](references/notation.md)):

| Question | View | Shows | Leaves out |
|---|---|---|---|
| Who uses it and what does it talk to? | context | people, the system as one box, external systems | everything inside |
| What runs, and how do the parts talk? | container | apps, data stores, queues, protocols on edges | hosts, IPs, replicas |
| Where does it run? | deployment | environments, nodes / clusters, zones, what is deployed on each | code structure |
| How does traffic reach it? | network | zones (edge, DMZ, app, data), subnets / CIDR, firewalls, ports | business roles |

One diagram answering two questions answers neither. Split it, and say which view a page is in its
subtitle.

## 3. Content rules (the checklist)

- [ ] **Minimal nodes**: icon + name + at most one short line (hostname, route, or tech such as
      `NestJS 10`). No status pills, versions beyond that line, table names, file paths, type chips
      or description boxes. Detail goes in the facts file.
- [ ] **No live state**: `Healthy`, `Down`, `No token`, counts. A diagram is not a dashboard.
- [ ] **Group, don't repeat**: people who use the system through the same door are one group with
      one edge; several third parties behind one integration are one group with one edge per
      protocol. Per-role or per-vendor edges are the usual source of clutter.
- [ ] **Zero crossings, no line hops.** If a crossing survives every layout, the graph is not
      planar (three sources each linked to the same three targets is K3,3): bundle at a group, do
      not draw a hop ([`references/layout-readability.md`](references/layout-readability.md)).
- [ ] **Flow one way**: users / internet on one side, data on the other; the request path reads
      left-to-right or top-to-bottom.
- [ ] **Nesting follows the real boundary**: cloud account > region > network > zone > subnet, or
      site > rack > host. Draw only the levels that change a decision.
- [ ] **Leave room to grow**: a group that will gain members ends with a dashed `+ add` slot.
- [ ] **Legend only for encodings actually drawn** (line styles, colours); none if there is one style.
- [ ] **Header**: system name + one subtitle line `<view> · <environment> · Updated dd/mm/yyyy`.
- [ ] **Icons are real marks**: the product's own logo, a pinned open icon set, or the renderer's
      built-in library; never an emoji or a look-alike. Record the source and licence beside the icons.

## 4. Page and type

- The house style sizes below are draw.io px on A2 (1 px ≈ 0.72 pt): 13 px detail lines are
  9.4 pt, 20 px names 14.4 pt.
- One page, ISO A-size: A2 landscape (594 × 420 mm) for a wall / meeting print, A3 for a desk,
  A4 only for a context view. Vector PDF for print; PNG at 300 dpi for a slide.
- Sizes at 100 % on paper: node names ≥ 14 pt, edge labels ≥ 9 pt, nothing below 9 pt.
- Thai text only in a font that has Thai glyphs (Sarabun, Prompt, Noto Sans Thai); never in a
  monospace slot that lacks them.
- Colour carries a meaning only with a second cue (shape, dash, label); text on fills meets
  WCAG 4.5 : 1.

## 5. Check, then look

```bash
uv run --no-project python skills/shipped/software-engineer/devops/system-diagram/scripts/drawio_kit.py --selftest
C="uv run skills/shipped/software-engineer/devops/system-diagram/scripts/check_diagram.py"
$C pdf  out/<system>-A2.pdf --paper A2                     # one page, exact A2, text layer present
$C png  out/<system>-A2.png --paper A2 --dpi 300           # 7016 × 4961 px, dpi stamped
$C text out/<system>.svg --min-font 9 --ban '\bHealthy\b' --ban '\bDown\b'   # project's banned words
$C --selftest
```

Each prints `PASS` / `FAIL` per check and exits 1 on a failure. Then open the PNG, zoom the busy
areas, and render the PDF: no overlap, nothing clipped, header centred, icons crisp, no crossings.
Passing the checker is not "done"; looking is.

## 6. Traps

- **Chromium `page.pdf` at 594 × 420 mm** gives a MediaBox about 0.3 pt too large; the checker allows
  1 mm. Rewrite the MediaBox only if a printer driver complains.
- **A label wider than the gap** it sits in: route the edge into the target's other side and put the
  label beside the vertical run instead of shrinking the text.
- **Icon sets drop brands between versions**: pin the icon-set version in the build script.
- **A diagram that leaks**: before sharing outside the team, strip real IPs, hostnames and customer
  names unless the reader needs them; the network view is the one that usually does.

## References

- [`references/notation.md`](references/notation.md): C4 levels, cloud provider icon and nesting
  rules, Kubernetes icons, network (L2 / L3) conventions, diagrams-as-code tools.
- [`references/reference-architectures.md`](references/reference-architectures.md): public reference
  architectures (cloud, edge, on-prem, small team, engineering blogs) and the components a realistic
  diagram has, zone by zone.
- [`references/layout-readability.md`](references/layout-readability.md): what the graph-drawing
  studies found (crossings first), planarity and bundling, layered layout, type sizes, colour, ISO
  paper sizes.
