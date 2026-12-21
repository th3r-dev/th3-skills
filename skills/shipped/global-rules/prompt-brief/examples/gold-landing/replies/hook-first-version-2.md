I reworked `index.html` so the gold is the brightest thing on the page and the buttons are quieter. I have no browser here, so **I haven't seen it rendered**. Please open it once at desktop width and once at phone width.

**What changed**
- **Gold:** the bars now sit on a very dark red instead of pale pink. They have stronger highlights and shadows, and a large 1 oz bar is in the header.
- **Yellow:** it is now only on the metal. Before, the yellow buttons and shop name competed with the bars.
- **Buttons:** Reserve is now a white outline that fills on hover. On desktop it has its own column; on phones it sits under the two prices. All buttons share one corner size.
- **Slop:** the three equal step columns are now a simple ruled list. The thick red bar on top of the reserve pop-up is gone.

The dark red replaces the bright red behind the header and prices. The original red stays on the notice strip, the links and the pop-up's main button.

**Done when**
- Met, by reading the code: Reserve has its own column on desktop, no yellow outside the bars, and prices match `FACTS.md`.
- Not checked: side scroll at 320, 390, 820 and 1440 px, and how the gold looks on screen.

**The brief I worked from**
```text
Goal:      Sample Gold page where gold is first thing seen, for buyers choosing a bar
Change:    index.html: header, price list, Reserve buttons, gold drawings, steps section
Keep:      every fact and price, sample notices, reserve dialog, shop red
Look:      gold on dark ground; yellow only on metal; one button shape
Avoid:     flat yellow bars on pale pink; yellow buttons competing with gold; three equal step columns
Done when: Reserve has own column on desktop; no yellow outside bars; prices match FACTS.md;
           no side scroll at 320, 390, 820, 1440 px
Assumed:   "weird" = four loud yellow buttons squeezed beside prices; red stays as brand colour
```

**Words to know**
- "gold not pop": **tonal contrast**. This is the light-to-dark difference between a thing and its background. Ask for more, and the background gets darker or the object gets brighter.
- "button weird": **visual hierarchy**. This is the order in which things get noticed. Say what comes first, and everything else gets quieter.
- "slop": **generic defaults**. These are layouts an AI picks when nobody chooses, like three equal columns. Name the one you see, and it gets replaced.

**Say it next time**
"Raise the tonal contrast so the gold bars stand out, and fix the visual hierarchy so the Reserve buttons don't compete with them. Replace generic defaults such as the three equal columns."