# Audiences: one set of facts, cut per reader

`doc-types.md` fixes the shape of a document. This file fixes its **depth**: who reads it, what question
they open it with, and what they never need to see. Pick the reader first, then the type, then cut.

All readers get the same facts. A PM report must never say something the developer report contradicts.
Only the amount of detail and the order change.

## Work from the fullest version down

1. Gather everything into the **developer report** first, even if nobody asked for one. It is the record
   every other version is cut from, and it is where a fact gets checked against the code, the ticket or
   the output.
2. Cut each other report from it with the table below: keep, rewrite into the reader's terms, or drop.
3. Check every number, date and status in a cut version against the developer report. They must match
   exactly. A rounded number gets a `~`.

## Who reads what

| Fact | Developer | PM | BA | QA | Ops / support | Executive / approver | Customer / end user |
|---|---|---|---|---|---|---|---|
| Outcome in one line | ✓ | ✓ first line | ✓ | ✓ | ✓ | ✓ only this + the ask | ✓ in their words |
| Value / impact (users, time, money, risk) | short | ✓ main section | ✓ per rule | - | - | ✓ | what they gain |
| Status vs plan, dates, what is late | ✓ | ✓ | - | - | - | ✓ | go-live date only |
| Decisions needed, with the deadline | ✓ | ✓ | ✓ main section | - | - | ✓ the ask | - |
| Risks and open issues | all, with cause | top 3, with owner (role) | business ones | test gaps | operational | top 1–2 | - |
| Behaviour change, before/after | ✓ | ✓ one line each | ✓ main section | ✓ | ✓ if it changes support | - | ✓ main section |
| Business rules touched | ✓ | - | ✓ | ✓ as cases | - | - | - |
| Root cause, design, trade-offs | ✓ main section | one sentence | - | - | if it recurs | - | - |
| Files, modules, PRs, commits | ✓ | - | - | PR link per ticket | - | - | - |
| Schema / migration / config / env changes | ✓ | - | - | test data impact | ✓ | - | - |
| Commands, logs, stack traces | ✓ excerpts | - | - | - | ✓ runbook form | - | - |
| Test evidence (counts, cases, results) | ✓ all | pass/fail totals | - | ✓ main section | smoke checks | - | - |
| Rollback | ✓ exact | "possible: yes/no, ~time" | - | - | ✓ exact | - | - |
| Known limits, follow-ups, tech debt | ✓ | as risks | - | - | ✓ | - | - |
| Internal paths, hostnames, handles | ✓ if team-only | never | never | env names only | ✓ if team-only | never | never |

`-` means drop it. Something left out of a cut version is not lost: the developer report keeps it.

## Developer report: รายงานสำหรับนักพัฒนา (Developer Report)

For: the next developer who has to change, debug or review this. They ask "what exactly was done, why,
and what will break?" **Show everything they would otherwise have to dig up.** Length follows the work.
Completeness matters more than brevity, but raw dumps stay out: paste an excerpt and say where the full
log lives.

```
# สรุป (Summary)                   3–5 lines: what changed, why, the result, what is still open
# บริบท (Context)                  the ticket, the symptom or requirement, constraints that shaped the fix
# สาเหตุ / การออกแบบ (Root cause / Design)   the cause traced to the line, the options considered, why this one
# การเปลี่ยนแปลง (Changes)          table: ไฟล์ / โมดูล | เปลี่ยนอะไร | เหตุผล | PR / commit
# ข้อมูลและการตั้งค่า (Data & config)   schema, migrations, env vars, feature flags, config keys, with old → new
# ผลการทดสอบ (Testing)              what ran (unit, integration, manual), counts, the cases that matter, evidence
# การ deploy และ rollback (Deploy & rollback)   order of steps, the exact rollback, data that cannot be rolled back
# ข้อจำกัดและงานค้าง (Limits & follow-ups)   known gaps, tech debt taken on, tickets to file
```

Rules: name the real function, table, endpoint and flag. A number has a unit and a source. "Not tested"
is written down, never hidden. A design choice states the option that was turned down.

## PM report: รายงานสำหรับผู้จัดการโครงการ (PM Report)

For: the project or product manager. They ask "is it done, what did we get for it, what do I need to
decide or tell people?" **Value and summary only, at most two pages.** A PM reads the first screen and
maybe the tables. Write each section so it still makes sense if it is the only one they read.

```
# สรุปผู้บริหาร (Summary)            3 lines: done / not done, the value in one number, the one thing they must act on
# คุณค่าที่ได้ (Value delivered)      table: สิ่งที่ส่งมอบ | ผลต่อผู้ใช้ / ธุรกิจ | ตัวชี้วัด (before → after)
# สถานะเทียบแผน (Status vs plan)     table: งาน | แผน | จริง | สถานะ (ตามแผน / ล่าช้า / เสี่ยง)
# สิ่งที่ต้องตัดสินใจ (Decisions needed)   table: เรื่อง | ทางเลือก | ผลกระทบ | ต้องตัดสินใจภายใน
# ความเสี่ยงและปัญหา (Risks & issues)   top 3: ความเสี่ยง | ผลกระทบ | สิ่งที่ทำอยู่ | ผู้รับผิดชอบ (role)
# ขั้นต่อไป (Next)                   dated next steps, 3–5 lines
```

Rules:
- Value is measured in what the business counts: users affected, minutes saved, errors avoided, cost,
  compliance, revenue. A technical result is translated ("query 4 s → 0.3 s" becomes "the order page opens
  in under a second instead of four"), and the source number stays in the developer report.
- No code, file names, PR numbers, stack names or jargon the PM would have to look up. Keep a term only
  if the PM already uses it (`deploy`, `release`, `UAT`).
- Every "late" or "at risk" has a reason and a new date or the decision that unblocks it.
- No good news without the number behind it, and no bad news without the next step.
- A release that goes to PM, BA and QA together is `software-engineer/release-docs`, not this skeleton.

## BA report: สรุปสำหรับ BA (BA Brief)

For: the business analyst. They ask "which business rules changed, and what do I still have to answer?"

```
# สรุป (Summary)                    what behaviour changed, in business terms
# กฎทางธุรกิจที่เปลี่ยน (Rule changes)   table: กฎ | เดิม | ใหม่ | ตัวอย่าง (ข้อมูลจริงที่ปิดข้อมูลแล้ว)
# คำถามที่ต้องตอบ (Open questions)     table: คำถาม | ทางเลือกที่ระบบรองรับ | กระทบอะไร | ต้องตอบภายใน
```

Only ask questions that a ticket, a test result or the code actually raises. Never invent options.

## QA brief: สรุปสำหรับ QA (QA Brief)

For: the tester. They ask "what do I test, where, with what, and what counts as a pass?" Use the test-plan
tables from `software-engineer/release-docs` (`TC | Ticket | Test Case | Expected Result | Actual Result |
Status`). Expected Results are checkable. Actual Result and Status stay blank. Accounts are named by role,
never with a password.

## Ops / support runbook: คู่มือดูแลระบบ (Runbook)

For: whoever runs it or answers the phone. They ask "how do I know it is healthy, and what do I do when
it is not?"

```
# ภาพรวม (Overview)                 what runs where, one diagram or table
# การตรวจสอบ (Health checks)          the command or screen, the healthy output
# ปัญหาที่พบบ่อย (Troubleshooting)     อาการ | สาเหตุ | วิธีแก้ | ส่งต่อใคร (role)
# Rollback                         the exact commands, how long it takes, what is lost
```

## Executive / approver summary: สรุปสำหรับผู้บริหาร (Executive Summary)

For: someone who signs off and reads one page. They ask "do I say yes, and what does it cost if I don't?"
One page: the verdict, the value in one number, the cost or risk, and **the ask** with a date. No tables
longer than five rows. Everything else is "see the PM report".

## Customer / end-user notice: แจ้งผู้ใช้งาน (User Notice)

For: the people who use the system. They ask "what changes for me, and do I have to do anything?"
What they will see differently, from when, what they must do (often nothing), and who to contact. Use
the user guide skeleton in `doc-types.md` if they need steps.

## When the request names no reader

- "Report", "สรุปงาน" with no reader: ask who reads it. If the user said to just build it, write the
  developer report and say which cut versions you can produce from it.
- "Report for my boss / lead / manager": PM report.
- "Write-up for the team", "handover", "postmortem": developer report.
- Several readers at once: one developer report plus a cut version per reader. One document that tries
  to serve every reader buries what each one needs.
