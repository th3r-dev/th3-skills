---
name: goalcup
description: Prepare a /goal Cup run (One Prompt, One Agent, 168 Hours, agentcommunity.org/goalcup) with a compact agent-kit that keeps to the event rules. Builds a frozen kit (agent-kit cost + persist, no board, plus the goalcup-run rules the agent follows inside the run), installs it into goalcup's own Claude Code home, checks the project folder and the prompt against the rules, and walks the practice run. For the Goal Cup event only, and only when the user calls it (/goalcup) or asks to work on the event. A normal build, a bench or a smoke test of th3-skills uses plans instead.
disable-model-invocation: true
---

# /goal Cup: a compact agent-kit for the run

**Only for the event, only when the user asks.** A normal build or a bench of th3-skills goes through
[`plans`](../../shipped/plans/SKILL.md) with the plugin: this kit leaves most skills out and adds rules that make no sense elsewhere.

The event's rules are the contract: `docs/RULES.md` in
[agentcommunity/goal-cup-proxy](https://github.com/agentcommunity/goal-cup-proxy), read at commit
`2e286fa` (December 2026). Re-read it before the window opens; the dates and judging criteria were still
moving. `K` below is `uv run --script <this skill>/scripts/kit.py`.

## Why a compact kit, not the plugin

Everything the harness loads at the start is part of the prompt and is published with the run (RULES
"Prepared agent setups"). Installing the whole th3-skills plugin would load every skill and hook into the
run, including hooks that rewrite the product (no-comments, mock names) and agent-kit's yes / no offer,
which is a question nobody may answer. The kit keeps only:

| In the kit | Why |
|---|---|
| `agent-kit/cost` and its Agent hook | cheapest tier per agent, at most 3 at once: a week on a plan limit |
| `agent-kit/persist` and its Stop / AskUserQuestion hooks | the run allows no questions; the session goes on until the checks pass |
| `agent-kit/SKILL.md`, slim | routes to the two above, no offer |
| `goalcup-run` | the rules the agent must keep: one harness, push cadence, MIT, `GOALCUP.md`, deadline |

Skills in `~/.agents/skills` are not in the kit, but the agent can open them; `goalcup-run` forbids it, because
what the agent reads must be in the disclosed copy.

| Left out | Rule it would break |
|---|---|
| `team` | hands work through GitHub issues and labels: the run's token has Contents and Workflows only, and a person may not touch them |
| the Paperclip board | its server can launch agents of other harnesses (one harness per run); a 3.2 GB image for a view nobody may act on |
| `prompt-cache`, `rag`, incsact, every other th3-skills skill | not needed; each one is more disclosed context |

## Steps

1. **Harness.** Claude Code CLI (`claude-code-cli`, verified on macOS Apple silicon only). Not the web app,
   the desktop app, `claude -p` or a cloud mode. On Linux or a VM, prove it with a practice run first.
2. **Set up goalcup:** install it, run `goalcup setup --harness claude-code-cli`, sign in, answer yes to
   running without approvals, choose the model there.
3. **Build and install the kit** from a clean commit of this repo:

   ```bash
   K build --out ~/.local/share/goalcup-kit
   K install --kit ~/.local/share/goalcup-kit --dry-run
   K install --kit ~/.local/share/goalcup-kit
   ```

   `build` refuses uncommitted sources (`--allow-dirty` for a practice kit), and writes `MANIFEST.txt`:
   the commit and a SHA-256 per file, the frozen copy the rules ask you to disclose. `install` copies the
   skills (refusing a kit that no longer matches its manifest) into the goalcup home's `skills/`, merges the three hooks into its `settings.json` (backup
   kept), turns off the AI credit line in that home's commits unless you set your own `attribution`, never touches `~/.claude`, and warns about anything else that home loads. `uv` must be on PATH:
   the hooks run through it. Keep the kit folder in place until judging ends.

   More th3-skills go in with `--with <shipped skill>` (repeatable), for example
   `--with th3-skills --with plans --with software-engineer --with global-rules`. Each is copied
   whole and listed on the manifest's `with:` line, so it is disclosed with the run. `build` refuses
   `agent-kit` (cost and persist are in already, the rest asks questions nobody answers), `security-team`
   (ARTEX is a second agent) and any skill only a person may call. `--no-comments-hook` (needs
   `--with software-engineer`) adds the no-comments PostToolUse hook, recorded as `hooks: kit, no-comments`.
   `--with design` copies only its page-building core (about 170 KB of 11 MB: no Figma, banner, reference-download or cutaway parts).
   A product with screens needs it: without it the first rehearsal came out working and plain.
   Every extra skill is more context on every turn, so add only what the product needs, and practise
   with the same kit you will run. `goalcup-run` wins where an extra skill disagrees (`plans` would open a
   ticket and a PR into `dev`, and only `main` is judged). Installing another kit removes the skills and
   the hook the earlier one added.
4. **Clean the account.** claude.ai connectors and synced plugins arrive at every launch. Turn off every one
   the run must not reach (mail, drive, trackers); they are context and a privacy leak.
5. **Write the prompt** from [`references/prompt-template.md`](references/prompt-template.md), then
   `K prompt ~/goal-prompt.txt`: length, `*`, lines starting with `/`, secrets, the MIT / `GOALCUP.md` /
   push asks, leftover placeholders.
6. **Practice** with `goalcup start --practice` in an empty folder, more than once: check that the agent
   loads `goalcup-run`, starts `persist`, refuses to ask, opens no skill outside the kit, and that
   `goalcup time-left` works.
7. **The run.** New public empty repository, fine-grained token for it (Contents and Workflows read and
   write, 30 days), project folder with `.gitignore` (`.env*`) and `.env.local`, then
   `K preflight ~/code/my-cup-run` before `goalcup start --repo <user>/<name> --prompt ~/goal-prompt.txt`.
   After the prompt you may type only "keep going".

## Is X allowed?

Answer from RULES with the line, and mark what the rules don't settle. The usual cases:

- **A library or service the agent uses** (a database, an API, a self-hosted tracker through MCP): allowed,
  prepared before the start, disclosed; a person may not touch it during the run.
- **An existing app as the base** (fork, clone, port): no, the result must be a fresh build, whatever its
  licence. GPL / AGPL code also can't ship under the required MIT.
- **An orchestrator that launches agents** (Paperclip and the like): no if it starts any other harness;
  unsettled if it starts only Claude Code. Ask goalcup@agentcommunity.org.

## Not settled by the rules

- **The persist Stop hook** sends the session back to work with a fixed text. It is prepared tooling, like the
  goal mode the rules allow, and not a human message, but no rule names hooks. Ask
  goalcup@agentcommunity.org before the window and keep the answer.
- **A plan's usage limit** over 168 hours: the event has no token limit, your plan does. On a small plan ask
  in the prompt to stop when the checks pass (no `--hold`). A practice run lasts 10 minutes, so measure a full
  rehearsal outside goalcup; an API key has no weekly limit but costs per token. Ask the organizers what you may do when
  the limit runs out mid-run: the rules only allow "keep going".

## Check

`uv run --script scripts/kit.py --selftest`, then `uv run --script kit/goalcup-run/scripts/deadline.py --selftest`
