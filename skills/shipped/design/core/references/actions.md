# Actions: the form follows the job

The default here is **one small rectangle with an icon and a word, used for everything**. A page built that way
passes a tidy check and still reads as a template: saving, going back, choosing a state and searching all look
alike, so the eye gets no help. Measured on a real build: one editor screen carried 15 boxes of the same shape,
five of them "Save". Pills everywhere are the second default, not the cure.

## 1. Pick the form from what the action does

| The action… | Form | Not |
|---|---|---|
| is the one next step of the view | The single filled button, the heaviest thing to press | Two filled buttons, or the same step outlined in the header |
| finishes a form | Filled button where the form ends. Form longer than the screen: a bar that stays in view and appears once something changed | A Save button per section |
| goes somewhere or back | A link, a breadcrumb, or the whole row, card or picture | An outlined button, an arrow in its own box on every card |
| picks one state of a few | Segmented control, or a switch for on / off, saved on press with Undo | Look-alike buttons plus "Set status" |
| searches or filters | One field with the icon inside, results as you type or on Enter; chips for filters in use | A field glued to a "Search" box |
| adds to a list | The next empty row, tile or page of that list | A button far from where the new thing lands |
| edits a short text | The text itself, editable in place | Read view, "Edit", form, "Save" |
| acts on one item of many | Press the row to open it; the rest in a menu at its end | Three buttons on every row |
| acts on several items | Select them, then one bar with the actions | The same button repeated |
| moves, sizes or orders | Drag or slide, with buttons or keys that do the same (WCAG 2.5.7) | Up and down boxes only |
| destroys | A quiet text action inside the menu or at the end, with Undo; a confirmation only when it can't be undone | A red button beside Save |
| is a tool used all day | A grouped toolbar, icon plus short label, with its key | A row of separate boxes |

An action that saves on press shows it there: the control changes, a tick appears, Undo stays a few seconds. Without
JavaScript the form still has its submit button.

**Count before drawing.** List the view's actions with their job. More than one filled, or more than four boxed ones
in one screenful, means some belong in the other rows of the table.

## 2. One plain family of shapes

Two or three forms, each with a job, all from the approved [design system](design-system.md). Before CSS:

1. Take height, corner, weight and fill from a reference you can open, and name it. All four corners are the same.
2. **The button is never the theme.** No knife, ticket, label or wood: a button shaped like an object looks like a costume and
   stops looking like a button. The subject belongs in the pictures.
3. Size shows rank: the main action is taller, wider or set in larger type. Colour alone is too little.
4. The icon goes where it helps: leading for a tool, trailing for a direction, none when the verb is enough. Not on
   every button.
5. A button sits in the composition: on the headline's baseline, spanning its column, at the end of the line it
   finishes, at the bottom edge on a phone. Not left over under a paragraph.

A product with its own button component keeps it. Then this file decides which action gets which variant.

## 3. Draw every state

| State | Shows |
|---|---|
| Rest | Can be pressed: fill, underline, handle or raised edge |
| Hover, pointer only | A change of form (fill slides in, underline grows, arrow moves 4 px), not only a darker shade |
| Press | Under the finger at once: moves 1–2 px or tightens |
| Focus | A ring at 3:1 that isn't the hover style |
| Busy | Same width, the verb in progress ("Sending…"), a second press ignored |
| Done | The tick or the new state in the same place |
| Can't | The reason beside it; a submit button stays active and points to the error |

## Check

| Id | Finding | By |
|---|---|---|
| `boxed-nav` | A link drawn as an outlined button | `glance.py` |
| `box-crowd` | Five or more boxed actions in one screenful | `glance.py` |
| `instant-press` | A button with no transition between its states | `glance.py` |
| `action-form` | An action whose form isn't the one for its job | critic, from the list in step 1 |
| `odd-corner` | A button whose corners differ | `glance.py` |
| `no-ref` | The button cites no reference | `system.py` |

Sources: [Android, Material 3 buttons](https://developer.android.com/develop/ui/compose/components/button)
(form by emphasis), [WCAG 2.2, 2.5.7 Dragging movements](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html).
