---
name: agent-kit
description: >-
  Compact agent-kit for a /goal Cup run, two sub-skills only. (1) cost: route each agent to the cheapest model tier that can finish it, give it a checkable finish line, skip agents the task doesn't need; (2) persist: keep the session on its goal until the checks pass, research instead of asking, log every assumption. Use WHENEVER you are about to spawn subagents, forks or parallel agents, pick a model for an agent, or work on a goal without being asked anything ("keep going", "don't ask me", "persistent mode").
---

# agent-kit, compact for the /goal Cup

Persistent mode is already chosen: the run allows no questions, so there is no yes / no offer. Read
[`../goalcup-run/SKILL.md`](../goalcup-run/SKILL.md) first; it decides where the two below disagree.

| When the work is… | Read | Script |
|---|---|---|
| spawning agents, which model, how many | `cost/SKILL.md` | `cost/scripts/agent_guard.py` (PreToolUse hook on Agent) |
| the goal, its checks, tasks, assumptions, owner steps, stuck agents | `persist/SKILL.md` | `persist/scripts/persist.py` (Stop and AskUserQuestion hook) |

Not in this kit, so links to them lead nowhere: `prompt-cache`, `team` (it hands work through GitHub
issues and labels, which the run's token cannot write and a person may not touch), `rag`, the Paperclip
board, and incsact. Leave `PAPERCLIP_*` unset; summaries go to `~/.local/state/agent-kit/persist/` only.
Use this harness's own web search for research.
