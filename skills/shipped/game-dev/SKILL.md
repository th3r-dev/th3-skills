---
name: game-dev
description: >-
  Game development, one skill with sub-skills, for any coding agent (Claude Code, Codex, Cursor,
  Gemini CLI). Runs one flow from idea to shipped game: an idea grill (market check, scope caps, dated
  milestones), a motivation-first design pass, a one-page
  brief, an engine, a first playable build that is run and looked at, then one feature a sitting
  until it is cut and shipped. (0) idea-grill: grill the idea one question at a time, check what
  already works on Roblox and how players use it, put the idea on a proven loop as one twist, cap
  the systems (one loop, a long ladder of tiers), and date the milestones (prototype, slice, alpha,
  beta, launch); its Roblox monetization reference covers passes, products, rewarded ads, Creator
  Rewards and fair speed-ups. (1) design-lens: design from player motivation (MDA read through
  Octalysis's core drives), with a white-hat / black-hat audit. (2) roblox: Roblox Studio with Luau
  in files (Rojo, Rokit, Selene, StyLua, Lune) and Studio's built-in MCP server wired to the agent
  for playtests. (3) modeling: 3D models made in the open Blender through its MCP add-on (a look after every stage, the .blend as source), with the craft from el4cteo/blender-skills and its asset-qa gate, exported to the
  engine's limits and checked before import; Meshy AI generation only when the user opts in. (4) roblox-vfx: Roblox visual effects with ParticleEmitter, Beam, Trail and Highlight under a fill-rate budget, the server deciding and the client rendering, plus a recipe for power abilities. (5) design-ui: the game's interface (HUD, shop, menus) as design-core applied to Roblox: an approved brief per surface with every state, phone-first layout in the safe insets, tokens from the game's look, the server deciding every purchase, checked in a Studio playtest per device. (6) engine-mcp: wire the agent to any engine's MCP server (Roblox, Unity, Unreal, Godot, Blender, web, Bevy), official first and pinned, so it can play, read the logs and take a screenshot. Use WHENEVER the work is "make a game", "game idea", "first game", "game scope", "too big",
  "milestones", "alpha", "beta", "what's popular on Roblox", "make Robux", "Game Pass", "Developer
  Product", "rewarded ads", "game design", "core loop",
  "why is this game not fun", "MDA", "Octalysis", "player motivation", "game brief", "GDD",
  "prototype a mechanic", "Roblox", "Roblox Studio", "Luau", "Rojo", "obby", "tycoon",
  "simulator", "Studio MCP", "Roblox UI", "HUD", "shop UI", "game UI", "ScreenGui", "ออกแบบ UI เกม Roblox", "3D model", "Blender", "low poly", "polycount", "Meshy", "VFX", "ParticleEmitter", "Beam", "Trail", "power ability", "เอฟเฟกต์", "MCP", "Unity MCP", "Unreal MCP", "Godot MCP", "Blender MCP", "Playwright MCP", "connect the agent to the engine", "ทำเกม", "ออกแบบเกม", "เกม Roblox", "ไอเดียเกม", "ขอบเขตเกม", "ทำเงิน Robux". Read the sub-skill's SKILL.md
  before acting.
---

# game-dev: sub-skills

| When the work is… | Read | Scripts |
|---|---|---|
| an idea to scope: the grill, what already works on Roblox, one twist on a proven loop, scope caps, the goal ladder, dated milestones (prototype, slice, alpha, beta, launch) | [`idea-grill/SKILL.md`](idea-grill/SKILL.md) | none |
| earning Robux: passes, products, subscriptions, rewarded ads, Creator Rewards, prices, fair speed-ups, DevEx math | [`roblox/references/monetization.md`](roblox/references/monetization.md) | none |
| a brief, "is this fun", a loop, rewards, player types, monetization ethics | [`design-lens/SKILL.md`](design-lens/SKILL.md) | none |
| Roblox Studio: set it up, wire the agent to Studio, build, test, playtest; Luau style (class + factory); deeper topics (DataStores, networking, UI, physics...) route to roblox-suite | [`roblox/SKILL.md`](roblox/SKILL.md), [`roblox/references/luau.md`](roblox/references/luau.md), agent playtests: [`roblox/references/agentic-playtest.md`](roblox/references/agentic-playtest.md) | `roblox/scripts/roblox_setup.py` (stdlib, `--dry-run`, `--selftest`) |
| the interface: HUD, shop, inventory, rewards, menus, onboarding prompts, mobile layout, UI tokens, a UI review | [`design-ui/SKILL.md`](design-ui/SKILL.md) (design-core applied to Roblox), its [`references/`](design-ui/references/) | none (the example's Luau is tested with Lune) |
| visual effects: particles, beams, trails, highlights, ability / power effects, the anime look (layers, timing, black layers, recolour), fill-rate budget | [`roblox-vfx/SKILL.md`](roblox-vfx/SKILL.md), [`roblox-vfx/references/particles.md`](roblox-vfx/references/particles.md), [`roblox-vfx/references/abilities.md`](roblox-vfx/references/abilities.md), [`roblox-vfx/references/look.md`](roblox-vfx/references/look.md) | none |
| a thumbnail, key art or update thumbnail for the game (what it is, the loop, the goal in one image) | the design skill's [`thumbnail-keyart`](../design/thumbnail-keyart/SKILL.md) (its brief takes the game read from `design/game-brief.md`) | design's `banner.py`, `bench.py`, `critic.py` |
| any engine's MCP server: pick it (official first), wire Claude/Codex/Cursor/Gemini/VS Code, prove the play-logs-screenshot loop | [`engine-mcp/SKILL.md`](engine-mcp/SKILL.md), `engine-mcp/references/<engine>.md` | `engine-mcp/scripts/engine_mcp.py` (stdlib, `--write`, `--selftest`) |
| setting the agent up before any Roblox work: the pinned toolchain, the three test tiers, and a doctor that stops a task whose capability is missing | [`harness/SKILL.md`](harness/SKILL.md), [`harness/references/tiers.md`](harness/references/tiers.md) | `harness/scripts/harness.py` (stdlib, `--for`, `--strict`, `--selftest`) |
| the build handed to a loop: issues from the brief, which role plays them, and the gates that get counted | [`references/agentic-build.md`](references/agentic-build.md) | `scripts/build_gates.py` (stdlib, `--from`, `--selftest`) |
| 3D models: made in the open Blender (MCP add-on, a look per stage), craft from blender-skills, its QA gate, export, check against the engine's limits; Meshy only on opt-in | [`modeling/SKILL.md`](modeling/SKILL.md) | `modeling/scripts/mesh_check.py`, `bench_model.py` (stdlib, `--selftest`), `modeling/scripts/blender_export.py` (inside Blender, `--dry-run`) |

## The flow

The order comes from [th3 Game Studio](https://github.com/th3r-dev/th3-game-studio), a fork of
[Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) that adds the
Roblox route. **If the project is a copy of that template** (its `CLAUDE.md` names the studio and
`.claude/skills/prototype/` exists), use its own commands at each step (`/start`, `/prototype`,
`/setup-engine`, `/dev-story`, `/cut`) and treat this file as the map. Otherwise run the steps here.

| # | Step | Done when |
|---|---|---|
| 1 | **Where are we.** No idea, an idea, a brief, or a game already. Skip to the step that fits | the person agrees on the starting step |
| 1b | **Grill and plan** (`idea-grill`): the grill, the market check, one twist on a proven loop, the scope caps, the goal ladder, dated milestones | the person says "scope locked" and every milestone has a date |
| 2 | **Design pass** (`design-lens`): who plays, which motivation the game serves, the loop that delivers it | the motivation, the loop and the first minute are written in one paragraph each |
| 3 | **One-page brief** at `design/game-brief.md`: the person's words kept, the scope and milestones from `design/idea-grill.md`, pitch, motivation, core loop, first minute, challenge, the features in build order, what is left for later | the person says "build it" |
| 3b | **Council the brief** ([`references/council.md`](references/council.md)): five opposed lenses pressure-test `design/game-brief.md` before any engine; the chairman applies the verdict | the brief has a Council Review section and the loop survived it |
| 3c | **Harness** (`harness`): the pinned toolchain, the three test tiers and `doctor --for <task>` before any task; a missing capability stops the work instead of being routed around | `doctor --strict` exits 0 for the task about to start |
| 4 | **Engine.** Web (any browser, nothing to install) unless the brief needs more. Roblox (`roblox`) when the players are on Roblox or the game is multiplayer and social. Godot, Unity or Unreal for big 3D, consoles or stores | the engine is set up and an empty project runs |
| 5 | **First build**: the core loop only, every value in one config file; placeholder shapes until the loop is fun, then models (`modeling`) | it was **run and looked at**: a browser screenshot, or a Studio playtest's output and capture |
| 6 | **Grow**: one feature a sitting. Name it, build it, run it, look at it, commit it. Check it against the brief's "keep" and "avoid". A feature with a screen gets its UI brief approved first (`design-ui`) | the feature is in a commit, with what was checked |
| 7 | **Cut and ship**: list what to cut, a polish list, the date it ships | the person signs off the list |

**Hand the build to a loop.** Steps 5–6 are one move repeated — name a feature, build it, run it,
look at it, commit it — so once the brief locks they can run as an agentic loop instead of by hand:
one GitHub issue per feature from the brief's build order, worked by role agents
([`agent-kit/team`](../agent-kit/team/SKILL.md)) with the `playtester` for Roblox. Design (steps
1–3) and the cut (step 7) stay with the person. How to shape the issues and brief each agent so it
keeps the gates below: [`references/agentic-build.md`](references/agentic-build.md).

**Lay it out for production.** From the first commit the repo carries the brief, the config, the
tests and a pinned toolchain, and the code cleans up after itself — a game another agent can pick up
and ship, not a prototype dump: [`references/production-layout.md`](references/production-layout.md).

**Remember across sittings.** Design decisions, playtest findings and what got cut go in a local,
Obsidian-compatible vault and ride into each agent's brief after the cached prefix, so a build that
spans weeks and several agents doesn't re-break what a past sitting fixed: [`references/memory.md`](references/memory.md).

## Rules every step keeps

- **Playable before paperwork.** One page of brief, then a build. More documents only when the
  person asks or a team needs them.
- **A check is a run, not a parse.** A step that changes what the player sees is not done until the
  game was started and looked at. A check that could not run is NOT ASSESSED, never a pass.
- **Look before review.** A change the player sees stays a draft until its author has captured it
  at every size in [design-ui's viewport matrix](design-ui/references/layout.md#viewport-matrix).
  Handing the look to a later playtester is how a game reaches its owner with eighteen defects in
  one sitting. A row judged only by eye is `OWNER EYE`, and it is never counted as a pass. The
  report lists every NOT ASSESSED row by name; a count of zero hides them. A visible defect
  against what was asked blocks the change; writing it up as a "known limit" doesn't clear it.
- **Test the placed result, not the plan.** A test that measures the plan passes while the game
  is broken: planks counted from the design model when the real ground had other heights, a cave
  floor faked on a server with no terrain. Measure what the engine placed, in the engine.
- **Three rounds, then change the approach.** After three fix rounds on one problem, stop and
  redesign or ask, instead of a fourth round of the same idea. One grounding fix took 21. When the
  build runs as a loop this is counted, not remembered: `scripts/build_gates.py`
  ([`references/agentic-build.md`](references/agentic-build.md#gates-that-count)). A fix to
  a hot path is timed before and after; one that made a tool eight times slower had to be reverted.
- **Scope stays put.** A new big idea goes into an issue, not into this build. Don't stack work
  on unmerged work. A change that removes a system lists everything that used it first (a removed
  farm left day-one quests asking for mobs that no longer existed). When feedback says to remove
  something shown in a screenshot, list every object in that screenshot and ask which ones go.
- **Every agent carries the instructions.** When the build runs as a loop, each agent's brief
  preloads this skill and ends with its feature's "Done when"; the reviewer blocks a PR that skipped
  a gate — no capture across the viewport matrix, a NOT ASSESSED row dropped, a fourth round on one
  problem, work stacked on unmerged work. An agent with no instruction and no finish line loops.
  See [`references/agentic-build.md`](references/agentic-build.md).
- **The person's words, literally.** Quote the ask in the brief. If the build differs from it,
  say how and ask, rather than reinterpreting.
- **The owner plays each milestone.** Before you hand a milestone over, run a scripted player
  journey from join through the first goal, a failure, the recovery and the sale. Each thing
  the owner reports becomes its own issue.
- **Ask before writing or installing.** Show the file list first; installs, downloads, account
  sign-ins and publishing are the person's yes.
- **No copies of existing games.** Genres and mechanics are free to use; another game's name,
  characters, art, music or levels are not.
- **The engine's docs over memory.** Engines change after any model's training; read the engine's
  current docs (or the reference the project pins) before writing API calls.

## Agents other than Claude

Every file here is plain Markdown plus stdlib Python, so any agent that can read files and run a
shell can follow it.

| Agent | How it loads the skill |
|---|---|
| Claude Code | `/plugin install th3-skills --marketplace th3r-dev/th3-skills`, or `npx skills@latest add th3r-dev/th3-skills --skill game-dev` |
| Codex CLI, Cursor, Gemini CLI, others | `npx skills@latest add th3r-dev/th3-skills --skill game-dev` installs it for the agents `skills` supports; otherwise point `AGENTS.md` / `.cursor/rules` / `GEMINI.md` at this file |
| An engine's MCP server | `engine-mcp/scripts/engine_mcp.py config --engine <roblox|unity|unreal|godot|blender|web|playwright|bevy> --client <claude|codex|cursor|gemini|vscode>` |

## Tests

```bash
cd skills/shipped/game-dev && uv venv && uv pip install --no-build pytest==9.2.0
uv run --no-project python -m pytest -q
uv run --no-project python roblox/scripts/roblox_setup.py --selftest
uv run --no-project python engine-mcp/scripts/engine_mcp.py --selftest
uv run --no-project python modeling/scripts/mesh_check.py --selftest
uv run --no-project python scripts/build_gates.py --selftest
uv run --no-project python harness/scripts/harness.py --selftest
```
