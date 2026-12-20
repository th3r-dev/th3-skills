---
name: global-rules
description: >-
  The rules that hold in every th3-skills job, whichever skill does the work. (1) report-style: how the agent
  reports in the conversation: the result first, the rest sorted by importance, short plain sentences with no AI
  filler, English by default and Thai only when the user asks; built from caveman, humanizer and kien-thai. (2)
  thai-mock-naming: fake Thai people, companies and ID data that are fake on sight and one grep finds. Use WHENEVER
  you report progress or a result, summarise or hand over work, or the user says "shorter", "too long", "compact",
  "sort it", "summarise", "report in Thai", "สรุปเป็นไทย", "ตอบเป็นไทย", "รายงานสั้น ๆ"; and before inventing any
  Thai name, company, national ID, phone or address for mock data, seed data, fixtures, demos or screenshots
  ("ข้อมูลตัวอย่าง", "ข้อมูลทดสอบ", "ชื่อสมมุติ"). Read the sub-skill's SKILL.md before acting.
---

# global-rules: sub-skills

| When the work is… | Read |
|---|---|
| Reporting to the user: an answer, progress, a result, a hand-over, a Thai version of one | [`report-style/SKILL.md`](report-style/SKILL.md) |
| Inventing a Thai person, company or identity record, or cleaning old mock data | [`thai-mock-naming/SKILL.md`](thai-mock-naming/SKILL.md) |

## Always on

In Claude Code the plugin prints [`session.md`](session.md), a short form of both, when a session starts. A project
turns that off with an empty `.no-global-rules` file in its root. Other agents: copy `session.md` into
`AGENTS.md`, `.cursor/rules` or `GEMINI.md`.

The user's own instructions win over everything here: their `CLAUDE.md`, a style mode they switched on
(caveman, for one), or what they ask for in the conversation.

## What it doesn't cover

- **Code**: the [software-engineer rules](../software-engineer/SKILL.md#rules-every-sub-skill-keeps).
- **Files for other people** (minutes, a release report, a ticket, a blog post): the skill that makes the file
  sets its language and layout. The conversation about that file still follows `report-style`.
- **The product's languages**: [`i18n`](../software-engineer/i18n/SKILL.md), English and Thai.
