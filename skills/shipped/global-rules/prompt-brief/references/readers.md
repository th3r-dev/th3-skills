# Who reads the brief

The facts stay the same. What changes is how much the reader already knows.

| Reader | Knows the chat | Give it |
|---|---|---|
| This session | yes | no brief: [work from their words](../SKILL.md#work-from-their-words) |
| An agent this session starts | no, unless it is a fork | the agent form |
| Codex, Cursor, Gemini CLI or another coding AI | no | the stand-alone form, in one block to copy |
| Midjourney, an image model, v0, Figma Make | no, and often not the project | the picture form or the screen form |

When the reader isn't named, it is this session. An open request to design something new skips these forms:
[pass it through](../SKILL.md#open-design-pass-it-through).

## An agent this session starts

Pick its model with [`agent-kit/cost`](../../../agent-kit/cost/SKILL.md).

```text
Goal:       <one result>
Scope:      <files or folders it may change>; don't touch <…>
Rules:      <the project's code rules it can't know>
Return:     <what to send back, and how long>
Done when:  <command and the output it must give>
```

Filled:

```text
Goal:       the date filter on the orders page keeps its value after a reload
Scope:      src/orders/; don't touch the API
Rules:      no comments in code; use the existing useQueryState helper
Return:     the changed files and the test output, under 100 words
Done when:  `npm test -- orders` passes with a new test that reloads the page
```

## Another coding AI

Standing alone means the facts are all there. It doesn't mean designing the result for the builder: layout stays open
unless the user chose it. It can't see this chat, so "the button we talked about" means nothing to it. Paths start at the repo root. Say what
was tried before, if anything was.

```text
Project:    <what it is, the stack, how to run it>
Goal:       <the result and who it is for>
Now:        <what happens today, with the exact error or a screenshot name>
Change:     <what to do, with file paths>
Keep:       <what must not change>
Done when:  <commands to run and what they should print>
If blocked: say what you couldn't check. Don't report it as passed.
```

Filled:

```text
Project:    a web shop in Next.js 15 and TypeScript. Run it with `npm run dev`.
Goal:       shoppers can see which button completes the order
Now:        on app/checkout/page.tsx, "Pay", "Back" and "Add coupon" are all the same filled blue button
Change:     keep "Pay" filled. Make "Back" a link and "Add coupon" a text button.
Keep:       the payment logic and the button labels
Done when:  `npm test` passes, and at 390 px wide "Pay" is the only filled button
If blocked: say what you couldn't check. Don't report it as passed.
```

## An image model

It draws what is named and handles "no …" badly in a sentence. Describe what is there, and put exclusions in the
tool's own field if it has one (Midjourney: `--no`). Any text in the picture goes in quotes, and short. Check the
tool's current options before adding a setting.

```text
Subject:     <the one thing, doing what>
Composition: <where it sits, camera angle, how much empty space and where>
Light:       <direction, hard or soft, time of day>
Colour:      <2 to 4 colours, and which one leads>
Medium:      <photo, screen print, vector, clay…>
Text:        "<exact words>", or none
Size:        <ratio or pixels>
Leave out:   <…>
```

Filled:

```text
Subject:     a hand-pulled espresso shot pouring into a small steel cup
Composition: cup low on the right, close side view, left half empty for a headline
Light:       hard morning light from the left, long shadow
Colour:      dark brown leads, warm cream background, one orange accent
Medium:      two-colour screen print with visible paper grain
Text:        none
Size:        16:9
Leave out:   people, logos, steam swirls
```

## A screen-building AI (v0, Figma Make)

Use the brief from [`SKILL.md`](../SKILL.md#the-brief-for-another-ai) and add what it can't look up: the facts to show, the
states it needs (empty, loading, error), the widths, and the colours and fonts as values. Sample people and companies are fake on
sight; Thai ones follow
[thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).

## Before it leaves this machine

- [ ] No password, key, token, internal host or address.
- [ ] No client name or real personal data, in the text or in a screenshot.
- [ ] No "as we discussed", "the same as before" or "that file".
