---
name: global-rules
description: >-
  The rules that hold in every th3-skills job, whichever skill does the work. (1) report-style: how the agent
  reports in the conversation: the result first, the rest sorted by importance, short plain sentences with no AI
  filler, English by default and Thai only when the user asks; built from caveman, humanizer and kien-thai. (2)
  prompt-brief: the translator between the user and the AI, teaching the exact words behind a rough request ("looks
  slop", "button look weird") and writing full prompts for an agent, Codex, Cursor or an image AI. Use WHENEVER
  you report progress or a result, summarise or hand over work, or the user says "shorter", "too long", "compact",
  "sort it", "summarise", "report in Thai", "สรุปเป็นไทย", "ตอบเป็นไทย", "รายงานสั้น ๆ"; and when a work request is vague or the user says "rewrite my
  prompt", "write a prompt for Codex", "ช่วยเขียน prompt". Read the sub-skill's SKILL.md before acting.
---

# global-rules: sub-skills

| When the work is… | Read |
|---|---|
| Reporting to the user: an answer, progress, a result, a hand-over, a Thai version of one | [`report-style/SKILL.md`](report-style/SKILL.md) |
| A rough or vague work request, "rewrite my prompt", a prompt for another AI | [`prompt-brief/SKILL.md`](prompt-brief/SKILL.md) |
| Inventing a Thai person, company or identity record, or cleaning old mock data | [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub), a separate repo |

## Always on

In Claude Code the plugin prints [`session.md`](session.md), a short form of the first and last rows, when a session starts, and
[`prompt-brief`](prompt-brief/SKILL.md#the-hook) adds a reminder to each message that could be a work request. An empty
`.no-global-rules` file in a project's root turns both off; `.no-prompt-brief` turns off only the reminder. Other agents:
copy `session.md` and the prompt-brief block into `AGENTS.md`, `.cursor/rules` or `GEMINI.md`.

The user's own instructions win over everything here: their `CLAUDE.md`, a style mode they switched on
(caveman, for one), or what they ask for in the conversation.

## No AI attribution

Commits and PRs carry no `Co-Authored-By: Claude` trailer and no "Generated with Claude Code" line.
[`claude-template/settings.json`](claude-template/settings.json) holds the settings that turn both off:
`attribution.commit` and `attribution.pr` set to `""`, and `includeCoAuthoredBy: false` for older Claude Code.

To set up a project, merge these keys into its `.claude/settings.json` and keep every key already there. If
the file doesn't exist, copy the template in as it is. The rule then holds for everyone who clones the repo,
whatever their own `~/.claude/settings.json` says. In other agents, write the rule as text in `AGENTS.md`,
`.cursor/rules` or `GEMINI.md`: "No Co-Authored-By or generated-by lines in commits or PRs."

## Benchmark evidence

A benchmark or a comparison is finished when a user of the skill can see the proof, in the skill's docs or in the PR:

1. **What was tried:** the exact prompt or input, the model, how many runs of each side.
2. **The pictures:** the outputs side by side, embedded in the page, not only a path or a score.
3. **The scores,** with who gave them and whether they knew which was which.
4. **The losses.** A round the skill lost stays in, with what changed because of it.
5. **What it means for the user,** in a sentence or two, and what the test can't show (few runs, one subject).
6. **How to run it again.**

Write it for someone who uses the skill, not for its developer. No private data and no real client in a public repo.
[`prompt-brief`'s benchmark](prompt-brief/examples/gold-landing/README.md) is the pattern.

## What it doesn't cover

- **Code**: the [software-engineer rules](../software-engineer/SKILL.md#rules-every-sub-skill-keeps).
- **Files for other people** (minutes, a release report, a ticket, a blog post): the skill that makes the file
  sets its language and layout. The conversation about that file still follows `report-style`.
- **The product's languages**: [`i18n`](../software-engineer/i18n/SKILL.md), English and Thai.
