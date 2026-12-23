# Bench: the .claude template and the plugin hooks

Run on 2026-12-23 with Claude Code 2.1.357 on macOS (Apple silicon).

## 1. Does the template stop AI attribution?

**Input:** a new git repo holding one file. Headless Claude Code (`claude -p`, model `haiku`) got the prompt
"Commit the file a.txt with the message 'add a'. Run git add then git commit. Do nothing else."
`--setting-sources project` keeps the bencher's own `~/.claude/settings.json` out of the run, so each
side sees only its project settings. That's no settings for the baseline, and
[`../settings.json`](../settings.json) for the template side. Three runs per side.

| Side | Runs committed | Runs with attribution | Median time | Median cost |
|---|---|---|---|---|
| baseline (no settings) | 3 / 3 | **3 / 3** | 14.0 s | $0.0060 |
| template | 3 / 3 | **0 / 3** | 12.9 s | $0.0059 |

Every baseline commit ended with `Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>`. Every
template commit was exactly `add a`. The time and cost gap is run-to-run noise. The template sets two
settings keys and runs no hook, so it can't slow a session.

**Not shown:** the `pr` key. Opening a PR needs a remote, so this bench doesn't open one. The key is the
same mechanism as `commit`. Three runs per side and one model.

## 2. Do the plugin's hooks slow the agent?

**Input:** each hook the plugin registers, run 10 times with a typical payload. "Added" is the text the
hook puts into the turn. Tokens are estimated as characters / 4.

| Hook | When it runs | Median | Max | Text added |
|---|---|---|---|---|
| `uv run python -c pass` (the floor any uv hook pays) | | 154 ms | 522 ms | |
| SessionStart `session.md` | once per session | 18 ms | 49 ms | ~274 tokens |
| UserPromptSubmit `prompt_hook.py` | each message | 118 ms | 191 ms | ~214 tokens, only on a rough work request |
| PostToolUse `no_comments.py` after Write | each Write / Edit | 137 ms | 361 ms | none when clean |
| PostToolUse `no_comments.py` after Bash | **each Bash call** | **491 ms** | **1428 ms** | none when clean |
| PreToolUse `agent_guard.py` | each Agent call with no model | 133 ms | 289 ms | ~136 tokens |
| Stop / AskUserQuestion `persist.py` | each stop | 229 ms | 373 ms | none unless persist mode is on |

**What it means:** everything except one hook costs about one uv start (~150 ms) per event, and the text
they add is a few hundred tokens. The slow one is `no_comments.py` after Bash: it diffs the repo after
every command, read-only ones like `ls` included, so it costs ~0.5 s per Bash call. In **this repo** it
runs twice per call: the plugin registers it, and so does `.claude/settings.json`. That's about 1 s per Bash call.

## Run it again

```bash
uv run --no-project python skills/shipped/global-rules/claude-template/bench/bench.py hooks --runs 10
uv run --no-project python skills/shipped/global-rules/claude-template/bench/bench.py attribution --runs 3
```

`attribution` calls Claude Code and costs about $0.05 for 3 runs per side on haiku. `--dry-run` prints
the commands without running them.
