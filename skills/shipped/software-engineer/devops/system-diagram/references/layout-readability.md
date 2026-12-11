# Readable node-link system diagrams: research notes

Scope: public sources only. Each rule names the source I fetched or searched. "(inferred)" marks my own
reasoning. "(secondary)" marks a claim I could only confirm through a citing page, not the paper itself.

## 1. Graph-drawing aesthetics: what the evidence says

| Rule | Evidence | Source |
|---|---|---|
| Minimise edge crossings first. | Purchase (1997) tested five aesthetics and tried to rank them. Abstract summary: "reducing the number of edge crosses is by far the most important aesthetic". | [S1] |
| Minimise bends and keep symmetry second. | Same study: bends and symmetry had smaller effects. | [S1] |
| Do not spend effort on min-angle or an orthogonal grid for comprehension alone. | Same study: maximising the minimum angle and orthogonal grid had no statistically significant effect. | [S1] |
| Symmetry evidence is weak. | The earlier pilot (Purchase, Cohen, James 1995) confirmed crossings and bends but could not support or reject symmetry (secondary). | [S2] |
| Aesthetics matter by task and domain. | Purchase, Carrington, Allder (2002): only some aesthetics affect usability significantly, and the semantic domain changes which ones to emphasise. | [S3] |
| Keep paths continuous (few bends along a route) and few branches off the path. | Ware, Purchase, Colpoys, McGill (2002): beyond path length, the two most influential factors for shortest-path finding were path continuity and edge crossings. | [S4] |

Ranking found by the 1997 study, as far as I could verify: crossings (by far the largest) > bends and
symmetry (smaller) > min-angle, orthogonality (not significant). I could not read the paper body (Springer
403/redirect), so the full numeric order between bends and symmetry is not confirmed.

Caveats for authors (inferred): the studies used small abstract graphs with task-based accuracy and time,
not labelled architecture diagrams. Treat the ranking as a priority order when rules conflict, not a law.
Orthogonal routing is still a good choice for system diagrams because it helps routing and label
placement, even though it did not show a comprehension effect (inferred).

## 2. Planarity limits and practical fixes

- K5 and K3,3 are the two forbidden minors: a graph is planar iff it has no subdivision of K5 or K3,3
  (Kuratowski). So some dependency sets cannot be drawn crossing-free in a plane. [S5]
- Practical test (inferred): if three producers each feed the same three consumers, expect an unavoidable
  crossing. Count it; do not fight it.
- Fix A, group or merge nodes. Replace a set of peers that share the same links with one group node (or a
  container box). A K3,3 becomes two groups and one edge (inferred; same idea as the confluent "traffic
  circle" below). C4 also says to use only the levels that add value rather than force detail into one view. [S6]
- Fix B, duplicate a node. Draw a shared node (for example "Auth" or "Logging") once per cluster with a marker
  such as a repeated name or a small "shared" icon, so its edges stay short. (inferred; no study found.)
- Fix C, confluent drawing. Merge edges into shared "tracks", like train lines, so crossings become
  overlapping paths. K3,3, K5, all complete bipartite K(n,m) and all K(n) have crossing-free confluent
  drawings. Not every graph does (4-D hypercube does not). Dickerson, Eppstein, Goodrich, Meng,
  JGAA 9(1) 31-52 (2005); arXiv cs/0212046. The paper targets software visualisation (data-flow, call graphs). [S7]
  In practice this is a bus or message-broker box that many nodes connect to (inferred).
- Fix D, edge bundling. Holten, "Hierarchical Edge Bundles", IEEE TVCG 12(5) 741-748 (2006): bundles edges
  along the hierarchy with a bundling-strength parameter beta in [0,1] (0 = straight lines, 1 = full bundle).
  Lower strength reduces ambiguity about which node connects to which (secondary, course pages). [S8]
  It needs a hierarchy to bundle along, so it suits clustered diagrams (inferred).
- Warning (inferred): bundles and buses hide which pairs are actually connected. Label the bus, and keep
  point-to-point edges when the pair matters.

## 3. Layered layout and routing

- Sugiyama framework (Sugiyama, Tagawa, Toda, IEEE SMC 11(2) 109-125, 1981). Four steps: cycle removal,
  layer assignment, crossing minimisation inside layers (median / adjacent swaps, long edges split into dummy
  vertices), coordinate assignment (Brandes-Koepf: linear time, at most two bends per edge). [S9]
- Why it fits left-to-right flow: most edges point one way, so layers read as stages. Break cycles by
  reversing edges; show feedback edges in a distinct line style (inferred).
- ELK Layered: Sugiyama-based; routing styles straight, orthogonal, splines; `edgeRouting` defaults to
  ORTHOGONAL in this algorithm and respects arbitrary port constraints, which suits block diagrams. [S10]
  Option `elk.direction` (default UNDEFINED, so set RIGHT for left-to-right) [S10]. Default spacings
  (node-node between layers 20, edge-node 10) are tight; raise them for labelled edges (inferred).
- ELK clusters: `hierarchyHandling` INCLUDE_CHILDREN lays out a node and its descendants in one run, which
  routes cross-hierarchy edges properly. SEPARATE_CHILDREN lays out each container alone, which is faster
  but edges cannot be optimised across containers. [S11]
- Graphviz dot: `splines=ortho` routes polylines of axis-aligned segments, but "does not handle ports or, in
  dot, edge labels". [S12] (inferred) For labelled edges use `splines=polyline` or put the label in the
  node, or choose ELK.
- Rule (inferred): pick one routing style per diagram; draw all edges orthogonal or all curved. Mixed
  styles look like different meanings.

## 4. Visual hierarchy, labels, count, colour

Labels and structure (C4, Simon Brown):
- Every diagram has a title stating type and scope, and a key/legend. [S13] [S14]
- Every line is labelled, the label matches the direction, and is specific ("Uses" alone is discouraged). [S13]
- Every element has a short description. [S13]
- Checklist questions include: do you understand every colour, shape, icon, border style, arrowhead and
  line style? [S14]
- Colour is not prescribed; keep it consistent and watch black-and-white print and colour blindness. [S13]
- Legend only for encodings actually used (inferred from S14: each unexplained encoding is a failed
  question; each unused legend entry is noise). Okabe-Ito advise direct labels over a separate colour key
  because matching colours across a distance is hard. [S15]
- Place edge labels near the middle or the source end, horizontal, on a background-coloured box so the line
  does not strike through the text (inferred; no study found).

Node count per view:
- Miller (1956) "7 plus or minus 2"; Miller himself said the number is not magical and the limit is in
  chunks. Cowan (2001) argues about 4 chunks. [S16]
- Rule (inferred from S16, S6): aim for about 5-9 top-level nodes per view, use containers as chunks, and
  split into another view when you pass about 15-20 nodes. C4's zoom levels are the way to split. [S6]
  The numbers are my engineering reading, not a published diagram limit.

Text size (guidance, not law):
- WCAG sets no minimum font size; SC 1.4.4 only requires 200% resize. [S17]
- University poster guides: 18 pt is the floor for captions and figure text, 24 pt or more for body. [S18]
  Slide guides: 18 pt is the common floor, 24-28 pt for large rooms. [S18]
- A WashU table gives 8 pt as comfortable only at book distance (about 0.35 m). [S18]
- Rule (inferred): print A4/A3 reading at arm length, 8-9 pt minimum for node labels, 7 pt absolute floor for
  secondary notes. Poster or wall display at 1 m or more: 18 pt minimum. Screen: 12 px minimum, 14 px preferred.

Colour:
- WCAG 2.2 SC 1.4.3: text contrast at least 4.5:1, or 3:1 for large text (18 pt, or 14 pt bold). SC 1.4.11:
  non-text elements (edges, node borders, icons that carry meaning) at least 3:1 against adjacent colours. [S19]
- SC 1.4.1: colour must not be the only way to convey information. Pair colour with shape, line style, or
  text. [S20] Okabe and Ito say the same: redundant coding with shape, dashes, hatching, thicker lines. [S15]
- Okabe-Ito palette (8 colours, Wong, Nature Methods 8(6) 441, 2011), hex from secondary sources [S21]:
  orange E69F00, sky blue 56B4E9, bluish green 009E73, yellow F0E442, blue 0072B2, vermillion D55E00,
  reddish purple CC79A7, black 000000. Okabe-Ito page advises dark blue or orange over sky blue or yellow for
  thin lines and small objects. [S15] Yellow and sky blue fail 4.5:1 as text on white; use them as fills with
  dark text (inferred; check each pair with a contrast tool).
- ColorBrewer (Brewer, Harrower, Penn State) offers qualitative schemes with a "colorblind safe" filter. [S22]
  A Wikipedia note says some Brewer palettes are not fully accessible [S23], so prefer Okabe-Ito for
  categories.
- Limit categories to about 4-6 hues (inferred); more than that needs labels, not colours.

## 5. Print sizes

ISO 216 A series (portrait, mm; ratio 1:sqrt 2; A0 = 1 m2; each size half the area of the previous) [S24].
Points and 300 dpi pixels are computed by me (1 pt = 1/72 in = 0.3528 mm; px = mm / 25.4 x 300).

| Size | mm | points (rounded) | px at 300 dpi |
|---|---|---|---|
| A0 | 841 x 1189 | 2384 x 3370 | 9933 x 14043 |
| A1 | 594 x 841 | 1684 x 2384 | 7016 x 9933 |
| A2 | 420 x 594 | 1191 x 1684 | 4961 x 7016 |
| A3 | 297 x 420 | 842 x 1191 | 3508 x 4961 |
| A4 | 210 x 297 | 595 x 842 | 2480 x 3508 |

- Landscape swaps width and height. A system diagram usually reads left to right, so landscape.
- Why vector PDF: vector shapes and fonts are resolution independent and "print very crisply even when
  resized"; a raster fixed at one resolution blurs when enlarged. [S25] Text in a vector PDF stays selectable
  and searchable (inferred). Embed fonts. Export PNG only for screens or slides, at 2x the display size.
- Design at final paper size so a 9 pt label is 9 pt on the page, not scaled (inferred).
- Keep a 10 mm margin so printers do not clip edges (inferred).

## Checklist for the diagram author

- [ ] Title with type and scope; legend present and lists only encodings used.
- [ ] Zero crossings, or each remaining crossing is justified (K3,3 / K5 case) and cannot be grouped away.
- [ ] Peer nodes with identical links merged into a group or bus; shared node duplicated if it removes long edges.
- [ ] One routing style (all orthogonal or all curved); few bends per edge; flow direction consistent.
- [ ] Layers read left to right; feedback edges drawn in a distinct style.
- [ ] 5-9 top-level nodes per view; larger systems split into zoom levels.
- [ ] Every edge labelled with intent and direction; label has a background and does not cross another line.
- [ ] Every node has a name and a short description or type.
- [ ] Text at least 8-9 pt on A4/A3 print, 18 pt on poster, 12-14 px on screen.
- [ ] Text contrast at least 4.5:1; edges and borders at least 3:1.
- [ ] Colour never the only cue: shape, line style or label also differs. Palette is Okabe-Ito or similar.
- [ ] Checked in greyscale and with a colour-blind simulator.
- [ ] Exported as vector PDF with embedded fonts; paper size chosen from ISO 216 table; PNG at 300 dpi only if needed.

## Sources

- [S1] Purchase, H. (1997). Which aesthetic has the greatest effect on human understanding? Graph Drawing GD 1997, LNCS 1353. https://www.springerprofessional.de/en/which-aesthetic-has-the-greatest-effect-on-human-understanding/13633544 (abstract summary read; full text https://link.springer.com/doi/10.1007/3-540-63938-1_67 was not readable)
- [S2] Purchase, Cohen, James (1995). Validating graph drawing aesthetics. LNCS 1027. https://link.springer.com/chapter/10.1007/BFb0021827 (pilot result via web search summary)
- [S3] Purchase, Carrington, Allder (2002). Empirical evaluation of aesthetics-based graph layout. Empirical Software Engineering 7(3), 233-255. DOI 10.1023/A:1016344215610 (via search record)
- [S4] Ware, Purchase, Colpoys, McGill (2002). Cognitive measurements of graph aesthetics. Information Visualization 1(2), 103-110. https://research.monash.edu/en/publications/cognitive-measurements-of-graph-aesthetics/ (via search summary)
- [S5] Planar graph, Kuratowski's theorem. https://en.wikipedia.org/wiki/Planar_graph
- [S6] C4 model, diagrams overview. https://c4model.com/diagrams
- [S7] Dickerson, Eppstein, Goodrich, Meng (2005). Confluent drawings. JGAA 9(1). https://arxiv.org/abs/cs/0212046 and https://ar5iv.labs.arxiv.org/html/cs/0212046
- [S8] Holten (2006). Hierarchical Edge Bundles. IEEE TVCG 12(5), 741-748. Course summaries: https://cg.tuwien.ac.at/courses/InfoVis/HallOfFame/2008/Gruppe11/Homepage/features.htm
- [S9] Layered graph drawing (Sugiyama 1981 reference). https://en.wikipedia.org/wiki/Layered_graph_drawing
- [S10] ELK Layered reference. https://eclipse.dev/elk/reference/algorithms/org-eclipse-elk-layered.html ; edgeRouting option https://eclipse.dev/elk/reference/options/org-eclipse-elk-edgeRouting.html
- [S11] ELK hierarchyHandling. https://eclipse.dev/elk/reference/options/org-eclipse-elk-hierarchyHandling.html
- [S12] Graphviz `splines` attribute. https://graphviz.org/docs/attrs/splines/
- [S13] C4 notation. https://c4model.com/diagrams/notation
- [S14] C4 review checklist. https://c4model.com/diagrams/checklist
- [S15] Okabe and Ito, Color Universal Design. https://jfly.uni-koeln.de/color/
- [S16] Miller (1956), Cowan (2001). https://en.wikipedia.org/wiki/The_Magical_Number_Seven,_Plus_or_Minus_Two
- [S17] WCAG 2.2 Understanding 1.4.4 Resize Text. https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html
- [S18] Poster and slide font guidance: https://guides.library.yale.edu/academic-poster-resources/accessibility ; https://knightadrc.wustl.edu/professionals-clinicians/poster-printing/fonts-posters/ ; https://ece.uwaterloo.ca/~dwharder/Presentations/Guidelines/VisualAids/TextFormat/Size/ (figures taken from search summaries)
- [S19] WCAG 2.2 SC 1.4.3 and 1.4.11. https://www.w3.org/TR/WCAG22/#contrast-minimum
- [S20] WCAG 2.2 SC 1.4.1 Use of Color. https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html
- [S21] Wong (2011), Points of view: Color blindness, Nature Methods 8, 441, doi 10.1038/nmeth.1618; hex values from https://mk.bcgsc.ca/colorblind/palettes.mhtml and https://conceptviz.app/blog/okabe-ito-palette-hex-codes-complete-reference (secondary; verify against the article figure)
- [S22] ColorBrewer. https://colorbrewer2.org/
- [S23] Color blindness, Brewer palettes note. https://en.wikipedia.org/wiki/Color_blindness (secondary: the page says ColorBrewer palettes are not all colour-blind safe, without naming which)
- [S24] Paper size (ISO 216). https://en.wikipedia.org/wiki/Paper_size
- [S25] Vector graphics. https://en.wikipedia.org/wiki/Vector_graphics
