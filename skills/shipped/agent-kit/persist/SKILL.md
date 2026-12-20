---
name: agent-kit-persist
description: Persistent mode, for a goal the user wants finished without being asked anything. The session sets checks that prove the goal, runs every independent piece of work in parallel, sends an unsure point to a research agent instead of the user, takes the best practice, logs the assumption, and goes on until the checks pass. Progress shows on a Paperclip board in a container, with a summary every few minutes for the person watching. Ships `persist.py` and a hook that keeps the session from stopping early or asking a question. Use WHENEVER the user says "persistent mode", "don't ask me", "no questions", "keep going until it's done", "run until the goal is complete", "work on it overnight", "just use best practice", "swarm it", "cook", "ทำจนเสร็จ", "ไม่ต้องถาม", "ทำต่อจนกว่าจะเสร็จ", "โหมดไม่ถาม".
---

# Persistent mode

*What could your agent build if you gave it a goal and got out of its way?* The user gives a goal and walks
away. Work until its checks pass; decide instead of asking. `P` below is
`uv run --script <agent-kit>/persist/scripts/persist.py`.

Turn it on only when the user asked for it in some wording, or said yes when agent-kit offered it
([the offer](../SKILL.md#persistent-mode-yes-or-no)). It changes when the session stops, and it spends
tokens until the goal is reached or the round limit ends it.

## The loop

1. **Set the goal.** Turn the request into commands that fail now and pass when the work is done (a test
   run, a build, a `--selftest`, a grep count), then:
   `P start "<goal>" --check "<command>" --check "<command>"`.
   For a goal no command can judge (a document, a design), write the acceptance list to a file, have a
   fresh reviewer agent mark each line PASS or FAIL in it, and let the check read that file.
   Then run `P watch --every 15` in the background: it writes the [summaries](#what-the-user-can-watch).
2. **Split it.** Add each piece with `P task add "<title>" --est <minutes> --after <id>`; it prints the new id,
   and `--after` names the pieces it waits for. The [estimate](#every-task-has-a-time) is required. Everything ready starts together, in one
   message, in the background; pieces that write the same files stay in sequence or get their own
   worktree. Tiers, briefs and the "is an agent worth it" test are [`../cost`](../cost/SKILL.md)'s; a few
   tool calls stay inline. A goal that is already a board of issues runs on [`../team`](../team/SKILL.md).
   Every brief carries the piece's id and these commands, so agents report their own progress at the same
   time: `P task start <id> --by <name>`, `P task note <id> "<what happened>"` at each milestone,
   `P task finish <id> --note "<result and its proof>"`.
3. **Keep moving.** `P status` marks what is ready. When a piece lands, check its finish line yourself, merge it in, and start whatever
   it unblocked. While one piece waits, work on another (`cost` rule 8).
4. **Prove it.** `P done` runs every check, and fails while a task is open (`P task drop` one that is no
   longer needed). A failure is the next piece of work; go back to 2. A check is
   changed only when it tests the wrong thing, never to get a pass, and the report says so.
5. **Report.** What changed, the check output, the assumptions, and what waits for the owner.
   `P status` prints the last two.

## Unsure? Research, decide, log

Never ask the user. Take the first step that settles it:

1. The repo, its docs and its history already answer it: follow them.
2. The choice is small and easy to undo: take the conventional option.
3. It matters and the answer is outside the repo: spawn a research agent on a cheap tier. Its brief is the
   question, the options, 2-4 primary sources (through [incsact](../SKILL.md#web-research-incsact)), and
   the return: one pick, the reason, what would change it. Several open questions go out as several
   agents at once, while the work that doesn't depend on them continues.
4. The sources disagree, or a wrong pick is costly: send two agents to argue opposite options, or try both
   in a small spike, and let the result decide.

Research ends after two passes on one question. Then take the option that is easiest to undo. Log each
decision with `P assume "<choice>" --why "<reason>"`, so the user can overturn it later.

## Every task has a time

The user should see at a glance what runs and when it ends.

- **Tasks:** `--est` is how long the agent needs, not a person. Base it on something: how long a similar task
  took in this run (`finished` lines show spent against estimate), the last run of the same test or build, size
  divided by measured speed for a download. With no basis, say in the title that it is a guess.
- **Background commands:** the running list shows the start of the command, so start with a label, its
  time in brackets: `: "wait for the board image (~5 min)"; until …`. Never start with a variable or a path. Fill in the
  tool's description field the same way.
- **One waiter per thing waited for.** Stop a waiter before starting its replacement.
- **Over its estimate** in a summary: check it once, then tell the user the new estimate and why.

## Stuck agents and shells

Nothing waits forever, and nobody polls. A running task with no update for 20 minutes (`--stuck`) makes
`P watch` print `STUCK #<id>` and exit, which wakes the session. Then:

1. Look once at the agent's or command's last output. If it is working, `P task note <id> "<what it is doing>"`
   resets the clock.
2. Otherwise stop it, by its own task id and only if this session started it (Claude Code: `TaskStop`).
   Keep what it left: commit or note any usable files.
3. `P task retry <id> --note "<why it hung>"`, and give the task to a fresh agent whose brief says what hung.
   A second hang: split the task or do it inline. A third: `P task drop` with the reason.
4. Start `P watch` again.

A brief for a slow step says to write a note before it starts. A shell command gets a timeout; a wait is one
background command that ends by itself on success **and** on failure, never a loop that can only succeed.
Wait on a process by its id (`kill -0 <pid>`): `pgrep -f <text>` matches the waiting shell itself and never ends.

## Short commands

| The user says | Do |
|---|---|
| "swarm", "swarm it" | split the current work into independent pieces, one owner per file, and start them together |
| "swarm harder" | add an agent only for a piece nobody owns, or a second look at a failing case |
| "swarm less", "save tokens", a usage limit | stop duplicate work and continue with one agent at most |
| "cook" | build it now, with routine details taken from the project |
| "giga cook" | build it, then try the cases most likely to break it and fix them |
| "I overcooked", "forget that" | drop only the part they walked back, and tell every agent working on it |

With nothing named, the command applies to the last unfinished request. A model the user names is used or
reported as unavailable, never swapped silently. Updates are short and carry proof: a result, not a plan.

**Lowest cost wins by default.** Work inline unless pieces are truly independent and each is worth an agent;
then at most 3 at once, on the cheapest tier that can finish, each brief only the files and facts it needs.
One reviewer at the end, not one per piece. "Swarm" raises how much runs at once, not the tier or the size of a brief.

**Failing again:** the same check failing twice for the same reason means the approach is wrong. Give a fresh agent
the failure and what was tried, without your theory, one tier up. A third failure: log it, and
move to the other pieces.

## What the user can watch

`P watch` writes a summary every `--every` minutes, whether or not an agent says anything: what finished with
its result, what is running with its time spent against its estimate, the time left, what is ready, failing checks, decisions made
without asking, and what waits for the user. `P summary` writes one now. Write notes for that reader: "login
works, 12 tests pass", not "updated auth.py". Summaries go to three places:

- the output of `P watch`;
- `~/.local/state/agent-kit/persist/<session>.md`, for `tail -f`;
- the board, as comments on the run's own issue, with one sub-issue per task.

### The board

[Paperclip](https://github.com/paperclipai/paperclip) (MIT), run in a container by default. It is optional:
without it the first two still work, so never hold up a goal to set it up, and don't ask about it once the
mode is on. The image is a 3.2 GB download and the container may use up to 3 GB of memory. Once per machine:

```bash
mkdir -p ~/.config/agent-kit && (umask 077; printf 'BETTER_AUTH_SECRET=%s\nPAPERCLIP_TOOL_ACTION_SIGNING_SECRET=%s\n' \
  "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > ~/.config/agent-kit/paperclip.env)
podman compose --env-file ~/.config/agent-kit/paperclip.env -f <agent-kit>/persist/board/compose.yaml up -d
```

Run the first command only once: new secrets sign everyone out. `docker compose` takes the same flags.
The rest is the user's:

1. Open <http://localhost:3110> (not `127.0.0.1`, which the login refuses) and sign up with a local account.
   Any email and password work: the account lives in the container's volume and nothing is mailed. The first
   account claims admin, so do this before opening the port to anyone else. Create a company.
2. Create the API key with the CLI inside the container. `auth login` prints a link to approve in that same
   browser; the last command prints the key once:

   ```bash
   pc() { podman exec -w /app -e PAPERCLIP_API_URL=http://localhost:3110 agent-kit-board-paperclip-1 \
     node cli/node_modules/tsx/dist/cli.mjs cli/src/index.ts "$@"; }
   pc auth login --no-browser
   pc company list
   pc token board create --name persist --ttl-days 90
   ```

3. Put the key in `PAPERCLIP_API_KEY` and the company id in `PAPERCLIP_COMPANY_ID`, in the `env` block of
   `.claude/settings.local.json` (kept out of git) or in the shell. `PAPERCLIP_API_URL` points at another
   server. An expired key only pauses the board; the updates wait for a new one.

Tasks stay assigned to the key's owner, so Paperclip shows the work and never starts agents of its own for
it. Updates go through one queue: agents can report at the same time, and a board that is down gets them later.
Task titles, notes and summaries are sent to that server, so keep secrets out of them.

## What no-questions doesn't cover

The mode removes questions. It grants no permission the user hasn't given. Merging, deleting
data, force-pushing, deploying, sending or publishing, spending money, and using credentials need the
user's own earlier approval. Without it, prepare the step up to its last command, log it with
`P owner "<step>"`, and do other work. A denied permission prompt goes on the same list; don't route
around it.

When only owner steps are left and the checks can't pass without them, `P stop "waiting for the owner"` and
report. A user who says stop or pause gets `P stop` at once. `P start --hold` is for a run nobody may
interrupt, such as a competition: it refuses `P stop`, so only passing checks or the round limit end it.

## The hook

The th3-skills plugin registers it, and it does nothing until a session runs `P start`. Then, for that
session only:

| Event | What it does |
|---|---|
| `Stop` | sends the session back to work with the goal and the failing checks. It lets the turn end while background agents or scheduled wake-ups are pending, since those resume the session. A background command counts only after `P wait`, because a dev server never ends |
| `PreToolUse` on `AskUserQuestion` | refuses the question and points to research, `assume` or `owner` |

It never runs a check, so a state file can't make it execute anything. After `--max-rounds` (30) it lets the
session stop and tells the user the goal wasn't reached. State is one JSON file per session in
`~/.local/state/agent-kit/persist/`, outside the repo.

Installed with `npx skills` instead of the plugin? Add this to `settings.json`:

```json
{"hooks": {
  "Stop": [{"hooks": [{"type": "command", "command": "uv run --script <agent-kit>/persist/scripts/persist.py hook"}]}],
  "PreToolUse": [{"matcher": "AskUserQuestion", "hooks": [{"type": "command", "command": "uv run --script <agent-kit>/persist/scripts/persist.py hook"}]}]}}
```

**Claude Code's own `/goal`** also keeps a session going, but only the user can type it, its judge reads the
transcript instead of running the checks, and it doesn't cover questions. Use one or the other, not both.

**Other agents (Codex, Cursor, Gemini CLI):** the loop and `persist.py` work the same without the hook. The
rule then rests on the agent: don't end the turn until `P done` exits 0 or `P stop` has a reason. Without a
session id in the environment, state is keyed by the working directory; pass `--session <name>` before the
command when two agents share a folder. With no subagents, do the pieces in order.

## Check

`uv run --script scripts/persist.py --selftest`
