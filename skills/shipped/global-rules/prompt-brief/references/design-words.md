# Design words: from a feeling to a fault

Find the word, look at the screen, and keep only the faults you can see there. A row lists candidates; it is not a
diagnosis. The rules behind each fault are in the design skill, linked at the end.

| They say | Look for | Technical term | Write in the brief | In plain words |
|---|---|---|---|---|
| slop, looks AI-made | purple gradient, glass cards, three equal cards, emoji icons, stock headline | generic defaults | name each default you see, and ban it | choices an AI makes when nobody tells it otherwise |
| weird, off, แปลก ๆ | things nearly but not quite lined up; mixed corner sizes; odd gaps | alignment and consistency | "align to one grid; one radius and one spacing scale" | things share the same invisible lines |
| button looks weird | every button equally loud; a text box and a button that look alike | visual hierarchy, affordance | "one filled button for the main action; the rest are links or menu items" | the most important thing stands out, and it looks pressable |
| messy, busy, รก | too many borders, colours or items at one level | grouping and density | "group related items; more space between groups than inside them" | things that belong together sit together |
| boring, plain, จืด | everything the same size; no picture of the real subject | contrast and focal point | "one focal point, taken from <the real subject>" | one thing your eye goes to first |
| make it pop | the main thing has the same weight as the rest | emphasis | "raise the main item by size or contrast, and quieten what is around it" | loud only works next to quiet |
| ugly, ไม่สวย | no single cause: check spacing, type and colour in that order | visual consistency | the one or two faults you can point at | name what is wrong, or it can't be fixed |
| too much text | sentences where a label or a picture would do | word budget, see first | "labels of 1 to 3 words; remove helper paragraphs" | you know what to do without reading |
| not explainable, don't understand it | the object, its state or the next step isn't visible | glanceability | "at a glance it shows what this is, its state and the next action" | one look answers "what is this?" |
| no concept, no idea behind it | decoration unrelated to the product | concept, art direction | "one idea from a real fact about the product, and say which" | one reason behind every choice |
| looks cheap | tight spacing, weak type, many effects, stretched pictures | finish and restraint | "fewer effects; steady spacing; sharp images at the right ratio" | fewer things, each done carefully |
| modern, clean, premium | no fault named: it is a wish | style direction | "style: open" plus any reference they gave | a mood; the AI needs an example or a pick |
| like Linear, like Apple | which part they like | reference | "take <layout / type / motion> from <brand>; don't copy its logo or words" | say what to borrow from it |
| can't read it, too small | small type, weak contrast, long lines | legibility, contrast ratio | "body text 16 px or more; contrast 4.5:1 or more" | dark enough and big enough |
| too big, empty | oversized header, unused width | scale and white space | "content uses the width at 1440 px; smaller header" | the space has a job |
| compact, "complicate" | padding, row height, repeated labels | density | "shorter rows and less padding; keep 44 px touch targets on phones" | more in view, still easy to tap |
| not smooth, feels slow | no feedback on press, jumps, long animations | feedback, motion, loading state | "show a response on press; loading state; respect reduced motion" | the screen answers when you touch it |
| breaks on phone | fixed widths, side scrolling | responsive layout | "works at 390, 820 and 1440 px with no side scroll" | the page rearranges for each screen size |
| colours don't match | too many hues, colour with no meaning | colour roles | "one accent for the main action; other colours only for a state" | each colour has one job |
| pages don't match | each page has its own buttons, type and spacing | design system, tokens | "use the project's components and tokens; list the gaps" | one shared box of parts for every page |

## Words that steer a new design

Offer these; don't add them to a prompt unasked. Take the ones that come from the subject, and prefer a word the subject
owns (a certificate has guilloche, a bar has a hallmark) to a general one.

| To control | Say | What it does |
|---|---|---|
| where things sit | asymmetric layout | uneven sides on purpose, so the eye moves |
| | editorial layout | big headline, columns and pictures, like a magazine |
| | specimen sheet | one object shown large, with labels around it |
| how numbers read | tabular figures | every digit the same width, so prices line up |
| how letters feel | humanist, grotesque, slab serif | written by hand; plain and mechanical; heavy and stamped |
| the picture | macro, cutaway, cast to scale | very close; opened up; true sizes side by side |
| light | raking light, chiaroscuro | low side light that shows texture; strong light against dark |
| surface | letterpress, risograph, guilloche | pressed ink; grainy flat inks; the fine woven lines on banknotes |
| colour | duotone, spot colour | two inks only; one loud colour on a quiet page |
| movement | staggered reveal, scrubbed by scroll | parts arrive one by one; motion follows the scroll |

A word that isn't here: ask what the person would see if it were fixed, and write that.

## Where the rules live

- Slop, boring, no concept: [`off-default.md`](../../../design/core/references/off-default.md)
- Too much text, not explainable: [`see-first.md`](../../../design/core/references/see-first.md)
- Buttons and links: [`actions.md`](../../../design/core/references/actions.md)
- Alignment, grouping, contrast, space: [`visual-principles.md`](../../../design/core/references/visual-principles.md)
- Widths, header, motion: [`page-structure.md`](../../../design/core/references/page-structure.md)
