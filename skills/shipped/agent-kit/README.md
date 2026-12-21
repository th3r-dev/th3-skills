<p align="center"><img src="assets/hero.svg" width="100%" alt="agent-kit: Cheaper agent runs. The right tier, a finish line, one cached prefix."></p>

# agent-kit

Agent toolkit, one skill with sub-skills for running agents cheaply and across tools.

| Sub-skill | What it does |
|---|---|
| [`cost`](cost/SKILL.md) | Routes each agent to the cheapest model tier that can finish it, gives it a checkable finish line, and skips agents the task doesn't need. A PreToolUse hook nudges every Agent call that sets no model |
| [`prompt-cache`](prompt-cache/SKILL.md) | Keeps agent prompt prefixes byte-identical so the prompt cache hits: a fingerprinted project outline, briefs that put it first and the task last, and per-agent hit rate from the session logs |
| [`rag`](rag/SKILL.md) | Project memory without breaking the cache: a local Obsidian-compatible vault (claude-obsidian layout) kept out of git, stdlib BM25 retrieval, briefs with retrieved notes after the cached prefix, and migration of a single progress file into notes |
| [`team`](team/SKILL.md) | Runs role agents as a team on a loop: the main session is the lead (`/team-tick`), workers take GitHub issues in their own worktrees and open draft PRs, a reviewer (and for games a playtester) hands on to the owner, every step a label or comment. `team.py` reads the board |
| [`persist`](persist/SKILL.md) | Persistent mode: works on a goal in parallel until its checks pass and asks nothing. Unsure points go to a research agent, the pick is logged as an assumption, and steps only the owner may take are listed at the end. Progress and a summary every few minutes go to a [Paperclip](https://github.com/paperclipai/paperclip) board in a container. A hook keeps the session from stopping early. Calling agent-kit asks yes / no before opening it |
| [`cross-agent`](cross-agent/SKILL.md) | Makes a skill or a whole project usable by any coding agent (Codex, Cursor, Gemini CLI, an MCP client), not just Claude, and hands work off between them. Built from interviewing a Codex session about what it read, skipped and worked around. Was the `cross-agent-skills` skill until 5.3.2 |

The agent's instructions are in [SKILL.md](SKILL.md).

```
npx skills@latest add th3r-dev/th3-skills --skill agent-kit
```
