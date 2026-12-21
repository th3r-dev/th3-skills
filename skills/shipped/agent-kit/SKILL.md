---
name: agent-kit
description: >-
  Agent toolkit, one skill with six sub-skills. (1) cost: route each agent to the cheapest model tier that can finish
  it, with a checkable finish line, and skip agents the task doesn't need. (2) prompt-cache: byte-identical prompt
  prefixes, briefs and hit rates. (3) team: a lead loop hands GitHub issues to role agents in their own worktrees. (4)
  rag: a local Obsidian-compatible vault as project memory. (5) persist: persistent mode, works until the goal's checks
  pass without asking. (6) cross-agent: make a skill or project work in any coding agent (Codex, Cursor, Gemini CLI, an
  MCP client), not just Claude, and hand work off between them. Use WHENEVER you are about to spawn subagents, forks,
  parallel agents or a Workflow, run /loop or ScheduleWakeup, pick a model for an agent, an MCP server is connected but
  its tools aren't listed, or the user says "cross-agent", "another agent", "not just Claude", "Codex built this",
  "works with Cursor/Gemini", "agent interop", "hand off between agents", "why did the other agent skip the flow",
  "save tokens", "agent cost", "which model", "prompt caching", "cache hit", "token usage", "ลด token", "agent team",
  "agentic loop", "orchestrate agents", "lead agent", "/team-tick", "ทีม agent", "persistent mode", "don't ask me",
  "keep going until it's done", "ทำจนเสร็จ", "ไม่ต้องถาม", "RAG", "project memory", "Obsidian vault", "claude-obsidian",
  or any skill needs web search, page reading or a browser (set up incsact first). Read the sub-skill's SKILL.md first.
---

# agent-kit: sub-skills

## Persistent mode: yes or no

**First step, before any other tool call or file, however small the task.** When the user calls agent-kit
themselves (`/th3-skills:agent-kit <task>`, "use agent-kit"), ask this with the question tool. With no
question tool, send it as the whole reply and end the turn:

> Open persistent mode? It works in parallel until the goal is done and won't ask you anything. **Yes / No**

- **Yes:** follow [`persist/SKILL.md`](persist/SKILL.md). That was the last question.
- **No:** work as usual and don't offer it again this session.
- **Skip the offer** when the user already chose in their own words ("don't ask me" is a yes), when the mode is
  already on, when the call only asks something about agent-kit, or when another skill or an agent loaded this one.

## Which sub-skill

| When the work is… | Read | Scripts |
|---|---|---|
| spawning agents, "which model for this agent", "too many agents", "agent cost" | [`cost/SKILL.md`](cost/SKILL.md) | `cost/scripts/agent_guard.py` (PreToolUse hook, `--selftest`) |
| fanning out agents that share context, /loop, "cache hit rate", "prompt caching" | [`prompt-cache/SKILL.md`](prompt-cache/SKILL.md) | `prompt-cache/scripts/pcache.py` (`build` · `brief` · `stats` · `--self-test`) |
| project memory for agents, RAG, an Obsidian vault, "move progress.md into notes" | [`rag/SKILL.md`](rag/SKILL.md) | `rag/scripts/vault.py` (`init` · `migrate` · `note` · `hot` · `index` · `query` · `--selftest`) |
| a team of role agents working issues on a loop, "lead agent", "/team-tick", handoff through GitHub | [`team/SKILL.md`](team/SKILL.md) | `team/scripts/team.py` (`doctor` · `board` · `next` · `claim` · `release` · `--selftest`) |
| "persistent mode", "don't ask me", "keep going until it's done", a goal to finish unattended | [`persist/SKILL.md`](persist/SKILL.md) | `persist/scripts/persist.py` (`start` · `task` · `summary` · `watch` · `assume` · `owner` · `wait` · `status` · `done` · `stop` · `hook` · `--selftest`) |
| "works with Codex / Cursor / Gemini", "not just Claude", handing work between different agents, a skill that assumes a tool the agent lacks | [`cross-agent/SKILL.md`](cross-agent/SKILL.md) | |

They chain: `cost` decides whether to spawn and on which tier; `prompt-cache` makes the briefs those
agents get share one cached prefix, then measures it; `team` runs them as a standing team on a
project's issues, using both; `rag` feeds them project memory without breaking the shared prefix; `persist` keeps one session on one goal until its checks pass,
spawning by `cost`'s rules. `cross-agent` stands apart: read it when the agent doing the work may not be Claude.

## Web research: incsact

Any th3-skills skill that searches the web, reads pages or drives a browser (references,
og:images, docs, CVEs) does it through [incsact](https://github.com/th3r-dev/incsact), an MCP server
with SearXNG search, page text, a headless browser and OCR. It works the same from any agent.

1. Check: the `get-web-search-summaries` tool is listed, or `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8930/mcp` answers.
2. If not, set it up from a clone of the repo: `podman compose up -d --build`, then
   `claude plugin marketplace add th3r-dev/incsact` and `claude plugin install incsact@incsact`
   (Codex: `codex plugin marketplace add th3r-dev/incsact`, then `codex plugin add incsact@incsact`).
   The plugin brings the `incsact-research` skill; follow it (search, read 2-4 primary sources, cite).
3. Use the agent's built-in web search only if incsact can't be started, and say so in the report.

## Rules every sub-skill keeps

- **No agent is free.** Count the brief, the re-read and the summary against doing it inline.
- **Measure, don't estimate.** Report hit rates and token counts from the session logs (`pcache.py stats`).
- **Never block the user's work.** The `cost` hook nudges; it doesn't refuse a call. The `persist` hook does
  refuse questions and early stops, but only in a session that started persistent mode.
- **Never idle on a wait.** Independent agents start together; while one waits (review, playtest, CI,
  the owner), the next ready task starts. Only dependent work waits (`cost` rule 8, `team` free slots).

## Tests

```bash
cd skills/shipped/agent-kit
uv run --script cost/scripts/agent_guard.py --selftest
uv run --script prompt-cache/scripts/pcache.py --self-test
uv run --script team/scripts/team.py --selftest
uv run --script rag/scripts/vault.py --selftest
uv run --script persist/scripts/persist.py --selftest
```
