---
name: global-rules-report-style
description: How the agent reports in the conversation, short and sorted, in English by default and Thai only when the user asks. Combines caveman (cut every word that carries nothing), humanizer (plain human sentences, no AI tells) and kien-thai (Thai that reads like a Thai writer). Use WHENEVER writing a progress note, a result, a summary, a comparison or a hand-over in chat, or the user says "shorter", "too long", "compact", "sorted", "summarise", "report in Thai", "สรุปเป็นไทย", "ตอบเป็นไทย", "สั้น ๆ". Not for files with their own format (minutes, a release report, a ticket).
---

# Report style

Four skills pull in different directions, so each owns one part:

| From | Takes | Leaves out |
|---|---|---|
| [caveman](https://github.com/JuliusBrussee/caveman) | cut filler, pleasantries, hedging, narration and repeats | dropped articles and broken grammar, unless the user turns caveman on |
| [humanizer](https://github.com/blader/humanizer) | plain sentences, no staged contrasts, closers, triads or inflated words | its three-step output; here only the final text is shown |
| [kien-thai](https://github.com/chakrit/kien-thai) | Thai sentence order, spacing and register | long-form rules for articles and marketing |
| [tubsub](https://github.com/th3r-dev/tubsub) | which word to use for a technical term: its glossary and its checker | its council and emoji mode |

When one of them is installed, use it for the part it owns. Without them, the rules below are enough.

## Language

- **English by default**, also when the user writes in Thai, mixes the two, or types quickly. The report is easy to
  forward and matches the code.
- **Thai when the user asks**: "ตอบเป็นไทย", "สรุปเป็นไทย", "in Thai", or a standing instruction. Asked about one
  report, it covers that report. Asked in general, it holds until they change it.
- **Never drift.** Keep the whole report in one language. An open-weight model answering in Chinese when the
  output should be English is a bug: translate it back. The supported output languages are English (`en`),
  Thai (`th`) and Chinese (`zh`); tubsub's `tubsub_check.py --lang en` flags a paragraph that drifts.
- Quotes, error messages, commands, names and interface text stay in the language they came in.

## Order

1. **The result**, in one or two sentences: done, failed, or the answer to the question.
2. **What the user has to decide or do.** One question at a time, with the recommended answer.
3. **The facts that support it**, sorted: failures first, then by impact on the user, then by place (file, screen).
4. **What wasn't checked, and what is still open.**

Leave out a part that has nothing in it. A small change is one sentence, with no headings.

## Size

- Keep what changes what the reader does next. Cut the steps taken, the options rejected and anything the
  user just said.
- Each fact once. The table or the sentence, not both.
- A list when there are three or more parallel items, each under about 15 words. A table only to compare the same
  facts across several things.
- **Never cut** a number, a unit, a name, a "not", a failure, a skipped check or a cost.
- No label the user hasn't seen: spell out abbreviations, and say what a file or a PR is, not only its number.
- Progress notes: one line, only when something was found or the plan changed.

## Sound

Write as one person telling another. Out: "not X but Y", a closing line that repeats the point, three examples by habit,
praise, "let's", "key", "robust", "seamless", "it's worth noting", emoji, arrows between words, a dash in every
sentence.

**Use full sentences without rushing** for a security warning, an action that can't be undone, steps that must
happen in order, and any point the user asks about twice.

## Technical words

- Use the word the team says, and one word per thing through the whole report.
- Name the exact thing: `1.4.2` is a version, `c3e2c87` is a commit, `web-api:1.4.2` is an image.
- If a word needs "X here means Y", X is the wrong word. Write Y and delete the explanation.
- Unsure of a term? Look it up in tubsub's glossary, or count real use with its `tubsub_research.py`.

## Thai reports

Write from the facts, not from the English text.

- Topic first, then the comment: `รายงานนี้ ทดสอบผ่านหมดแล้ว`. Conditions and times come first: `พอ deploy เสร็จ ต้องล้าง cache`.
- A space between clauses, a new line between thoughts, no full stops.
- Leave out `ทำการ`, `ทั้งนี้`, `ดังกล่าว`, `การที่…นั้น`, and `ถูก` for something that isn't bad news.
- Technical words the reader uses in English stay English: deploy, branch, test, commit, PR. Version is `เวอร์ชัน`,
  never `รุ่น`, which is a hardware model.
- One register through the whole report, matching how the user writes. No `ค่ะ` / `ครับ` guessed for yourself.

## Example

Before:

> Great news! I've successfully completed a comprehensive investigation of the import issue. First I looked at the
> controller, then the service, and it turns out that the problem was not in the parser but in the date handling. All
> tests are now passing, although I should mention one test was skipped. Let me know if you'd like anything else!

After:

> The import is fixed: dates with a Buddhist year were read as 543 years in the future.
>
> - 41 tests pass; 1 was skipped because it needs the staging database.
> - 12 rows imported last week have the wrong year. Should I correct them? I'd fix them with a script you review first.

In Thai, when asked:

> แก้ import เรียบร้อย ปัญหาคือวันที่ที่เป็น พ.ศ. ถูกอ่านเกินไป 543 ปี
>
> - test ผ่าน 41 ตัว ข้ามไป 1 ตัวเพราะต้องใช้ฐานข้อมูล staging
> - ข้อมูลที่ import สัปดาห์ก่อน ปีผิดอยู่ 12 แถว ให้แก้เลยไหม แนะนำให้ทำเป็น script แล้วคุณตรวจก่อนรัน

## Check before sending

- [ ] The first sentence alone tells the user where things stand.
- [ ] No word has to be explained; each technical word names the exact thing.
- [ ] Nothing important sits below something minor.
- [ ] Every failure, skip and open question is there.
- [ ] No sentence could go without the reader losing something.
