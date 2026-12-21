I reworked `index.html` so the gold bars should now stand out first. I haven't seen it rendered: I have no browser here, so open it and check it at phone and desktop width.

**What changed**
- **Gold:** the bars now lie on deep red instead of pale pink, with stronger highlights and shadows. Gold colour is used only on the bars. Tablet and desktop also get a large 1 oz bar in the header.
- **Buttons:** the four Reserve buttons were bright yellow and competed with the bars. They now have a white outline and fill white on hover.
- **Slop:** the three equal columns, thick red stripes and pink page colour are gone. The lower sections share one grid on desktop, with the heading left and content right.

The reserve script is unchanged. I reworded one note to say "The bars in this list are drawn in proportion", because the header bar is not to that scale.

**Brief I worked from**
```text
Goal:      Sample Gold page where the gold bars are what you notice first
Change:    index.html: bar background, bar shading, Reserve buttons, section layout
Keep:      every fact and price, reserve flow, dialog, red as shop colour
Look:      gold colour only on metal; bars on deep red; Reserve buttons outlined, all one style;
           sections on one shared grid
Avoid:     yellow buttons, pale pink page, three equal columns, thick red accent stripes
Assumed:   "button weird" = four yellow Reserve buttons, louder than the bars;
           "gold not pop" = small bars on pale pink, with flat shading
```

**Done when**
- Not checked: no side scroll at 390, 820 and 1440 px.
- Met: no yellow outside the bar drawings.
- Met: all eight prices match `FACTS.md`.

**Words to know**
- "gold not pop": **colour roles**. Each colour gets one job. Say it, and gold stays on the metal instead of spreading to buttons.
- "button weird": **visual hierarchy**. The most important thing stands out first. Say what comes first, and the rest gets quieter.
- "slop": **generic defaults**. These are choices an AI makes when nobody says otherwise. Name one, such as "three equal columns", and it can be removed.

**Say it next time**

"Fix the visual hierarchy on the Sample Gold page: bars first, prices second, Reserve buttons quieter. Give gold one colour role, the metal only, and remove generic defaults such as three equal columns."