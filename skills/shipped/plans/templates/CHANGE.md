# Change: <feature>, <what changes in a few words>

Status: draft

## 1. Why
<The problem with today's behaviour, who has it, and how they notice.>

## 2. Today
What the feature does now, checked in the code or the running app, not from memory.

| Behaviour | Where it is seen | Source |
|---|---|---|
| <what happens> | <screen, API, file> | <file:line, or the screenshot> |

Screens it changes: <none, or a picture of each one as it is now, taken before the first edit>

Original spec: <link, or "none found">

## 3. After the change
Numbered, one behaviour each, each one a test can pass or fail.

- CR-1: <system> shall <new behaviour> when <condition>. Replaces: <row of Today, or "new">
- CR-2: ...

### Where values come from
| Value | Source at run time | Default |
|---|---|---|

## 4. What must not change
Everything near the change that users or other systems rely on. Each row gets a regression test that passes before the
change and after it.

- KEEP-1: <behaviour that stays exactly as it is>
- KEEP-n: <for each reworked screen, what people can do there today, by mouse, touch and keyboard>
- KEEP-2: ...

## 5. Who and what it touches
| Touched | Effect | What has to happen |
|---|---|---|
| Existing data | <none, or which records> | <none, or the migration> |
| Other callers, APIs, exports | | |
| Roles and permissions | | |
| Screens and translations | <none, same, new or rework> | <none, or the design steps, and the words in every language> |
| Docs and training | | |
| Running cost, with a year of data stored | <none, or what it uses a day against which limit> | <none, or a CR that caps it> |

Does the system grow (a part, stored data, sign-in or roles, deployment, new sections)? <no; or what, and then
`--system grows` and `ARCHITECTURE.md` before any code>

## 6. Release and undo
- **Release:** <all at once, or behind a setting, and who switches it on>
- **Undo:** <the steps back, and what happens to data written in the meantime>

## 7. Done means
<The conditions that make this finished, each one yes or no.>

## 8. Left out
<Related ideas that are not part of this change, and why.>

## 9. Assumptions
<Every decision made without asking, with a one-line reason.>
