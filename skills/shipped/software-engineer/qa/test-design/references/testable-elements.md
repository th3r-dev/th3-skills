# Elements a test can find, decided at design time

A test that finds a button by its CSS class breaks when the style changes, and one that finds it by its
words breaks when the language does. So the id of each element a test needs is **part of the design**,
written before the code, next to the screen it belongs to.

Three skills share one file, `design/elements.toon`:

| Who | Does |
|---|---|
| [design](../../../../design/core/references/workflow.md#6-hand-off) | writes the map with the screen: which elements matter, their role, message and states |
| [flow-coder](../../../flow-coder/SKILL.md) | puts each id on the real element, and adds a row for anything it had to add |
| [qa](../SKILL.md) | writes cases and tests against the map before the screen is finished |

## The map

```
attribute: data-testid
elements[6]{screen,id,role,message,states,does}:
  login,login-email,textbox,login.email,default|error,
  login,login-submit,button,login.submit,default|busy|disabled,opens the board
  login,login-error,alert,login.failed,shown,
  board,board-task[],listitem,,default|done|late,
  board,board-task-done,checkbox,board.task.done,on|off,marks the task done
  board,board-empty,status,board.empty,shown,
```

- **What gets a row:** what a person presses, fills or must read to know the result: controls, the error,
  the empty state, the row of a list, the total. Not wrappers, icons or decoration.
- **`id`** is `<screen>-<thing>` or `<screen>-<thing>-<part>`, lower case with hyphens. It names the job,
  not the look or the position: `board-add`, never `blue-button` or `button-3`. Once a test uses it, it only
  changes together with the test.
- **`[]`** marks an element that repeats. Every copy has the same test id, and the record's own key sits in a
  second attribute (`data-task-id="…"`). Never put a counter or the row number in the id.
- **`role`** is the element's ARIA role, which a real `<button>` or `<input>` has already. No fitting role
  usually means the wrong HTML element.
- **`message`** is the catalog key of its words ([i18n](../../../i18n/SKILL.md)), so a test can check the text in
  each language. Empty when the words are data.

## In the code

`data-testid` carries the id. `id` stays for what HTML needs it for (`label for`, `aria-describedby`,
anchors). If the project already uses another attribute (`id`, `data-cy`, `data-test`), keep it and name it
on the `attribute` line.

Write the id as a plain string in the markup, so it can be searched and checked. A shared component takes
it as a property and puts it on the element a person touches, not on a wrapper. The ids stay in the
production build: they hold no secret, and the tests then run on what ships.

## In the tests

| Need | Use |
|---|---|
| Find an element in any language | the test id |
| Prove a person, or a screen reader, can use it | role and name: `getByRole("button", {name: t("login.submit")})` |
| One row of a list | the test id, narrowed by the record's key |
| Its words | the message from the catalog, once per language |
| Never | XPath by position, CSS classes, translated text typed into the test, a fixed wait |

| Tool | By test id |
|---|---|
| Playwright | `page.getByTestId("login-submit")` |
| Robot Framework SeleniumLibrary | `data:testid:login-submit` |
| Selenium, Cypress, anything with CSS | `[data-testid="login-submit"]` |

Use the id to find and the role to prove: at least one test per control goes through its role, or a button
nobody can reach with a keyboard still passes.

**Shadow DOM:** Playwright looks inside an open shadow root; Selenium must enter it first (`shadow_root`, then
a CSS selector). Nothing looks inside a closed one, so ask for an open root while the component is
still a design.

## Check

```bash
uv run --script scripts/elements.py design/elements.toon src            # run from the project root
```

Exit 1 when the map has a bad or repeated id, when the code lacks an id from the map, or when it has one the
map doesn't. It reads source text: an id built at run time is listed as `dynamic` and has to be checked in
the browser. An element counts as tested only when a run on the real app finds it.

Test first at the level that answers the question: a rule or a calculation belongs in a unit or API test, which
is faster and breaks less. Screen tests prove the main path, the errors and the roles.

Sources: [Playwright, locators](https://playwright.dev/docs/locators),
[SeleniumLibrary, locating elements](https://robotframework.org/SeleniumLibrary/SeleniumLibrary.html#Locating%20elements),
[MDN, shadow DOM](https://developer.mozilla.org/en-US/docs/Web/API/Web_components/Using_shadow_DOM).
