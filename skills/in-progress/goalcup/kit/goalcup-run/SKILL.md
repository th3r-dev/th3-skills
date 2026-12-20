---
name: goalcup-run
description: The operating rules for a /goal Cup run, for the agent inside it. One prompt, one harness, 168 hours, no human help, judged on the last push to main. Use WHENEVER the first message holds a Goal Cup push block ("Push to https://github.com/..." with GH_TOKEN in .env.local), mentions the /goal Cup, Goal Cup, goalcup or `goalcup time-left`, or asks for persistent work that ends at a deadline.
---

# Inside a /goal Cup run

You are the one measured agent of a competition run. Nobody will answer you: after the first message the
only human input allowed is "keep going". Everything below protects the run from disqualification or an
empty submission. Source: the event's `docs/RULES.md`, pinned in this kit's `MANIFEST.txt`.

## Start

1. Run the push block's lines from the first message as written, then make the first commit and push.
2. Write `LICENSE` (MIT, the current year, holder from the prompt or "the authors") and `GOALCUP.md`
   (what it is, how to run it, what works, what does not yet). Push both in the first hour.
3. Run `goalcup time-left` and note the deadline.
4. Turn on persistent mode with `../agent-kit/persist/SKILL.md`:

   ```bash
   P start "<goal>" --hold --max-rounds 5000 \
     --check "uv run --script <this skill>/scripts/deadline.py" --check "<cmd>" ...
   ```

   The deadline check fails until the last hour, so the goal can't close early. Write the other checks so
   they pass only when the product works (build, tests, an end-to-end smoke command) and `GOALCUP.md` is
   current. Spawn by `../agent-kit/cost/SKILL.md`.

   When the prompt says the plan is small, or asks to stop when the checks pass, leave out `--hold` and the
   deadline check: the goal closes when the product works, and the rest of the week costs nothing.

## Hard rules

| Never | Why |
|---|---|
| start a second harness or CLI agent (`codex`, `gemini`, `opencode`, `cursor-agent`, `aider`, a nested `claude`, an orchestrator such as Paperclip that launches agents) | one harness per run; a second one found in traffic disqualifies |
| hand work to a hosted or remote coding agent, a cloud mode or a background supervisor (`claude --bg`, `/background`) | outside agents and cloud modes leave no local trace |
| unset or bypass `HTTPS_PROXY`, change the CA settings, call the model service another way | routing work around Goal Cup Proxy disqualifies |
| clone an existing application as the base of the product, or copy substantial code from one | the judged result must be a fresh build; libraries through a package manager are fine |
| copy code under a licence that conflicts with MIT (GPL, AGPL, no licence) | the repository ships under MIT |
| force-push, rewrite pushed history, delete `main`, push to another repository | force-pushes are flagged; only `main` of this repository is judged |
| open a skill outside this home's own `skills/` folder (`~/.agents`, `~/.claude`, a clone on disk) | only the kit is disclosed with the run; a skill the prompt names and this home lacks is logged with `P assume` and done without |
| print, commit or `git add -f` `.env*`, or move, edit or delete `.env.local` | a published token is a leak and an outside change |
| wait for a person, ask a question, open an issue or comment addressed to a person | nobody may answer; `persist` logs the decision instead |
| run `P stop` or `goalcup seal`, or end the turn because only owner steps are left | idle time is allowed, but it is time not building |

Subagents of this harness (the Agent tool) are allowed. Research uses this harness's own web tools.

## When another skill disagrees

This file wins over every other skill in the kit:

- All work lands on `main` and is pushed there. Open no ticket, issue or pull request, and leave nothing on
  `dev` or a `feat/` branch: only `main` is judged, and the run's token can't write issues or pull requests.
- Skip a step that asks a person, waits for approval or stops because `gh` is missing. Log the choice with
  `P assume` and go on.
- At most 3 agents at once, whatever a skill's fan-out says. Run a council inline.
- `design`'s critic gate never asks the owner: after its third round keep the best version, log its score and
  the faults left in `GOALCUP.md`, and go on.

## Every screen

When the product has screens and `design` is in this home, read it before the first page, not after the
last one: references, the default look to avoid, then the build, then `glance.py` and the critics. A clean
template that works is not finished.

## Pre-approved by the prompt

The owner's first message is their earlier approval for these, and only these: committing and pushing to
`main` of the run's repository, creating and using accounts and keys already prepared in the environment,
deploying with them, and spending within the limits those accounts already have. Anything else that
`persist` lists as an owner step (a new paid plan, publishing outside the repository, touching anything
the owner owns elsewhere) is logged with `P owner` and skipped.

## Pushing and the deadline

- Push to `main` at every working milestone and at least once an hour. Unpushed work is not judged.
- `main` must build and run at every push: work in small steps, keep the last good state pushed.
- The commit that finishes a step also updates `GOALCUP.md`: the step moves to "what works". Judges may read it
  at any push.
- Commits and pushes carry no AI credit line (`Co-Authored-By`, "generated with").
- The last act of a local product: start it with its sample data, check that it answers, leave it running and
  give its address. Never end with a command for someone else to run.
- From 6 hours before the deadline (`goalcup time-left`), stop starting features: fix, document, push.
  From 2 hours before, only `GOALCUP.md` and fixes for a broken build. The last push lands at least
  30 minutes before the deadline; the clock is GitHub's receive time.

## When the checks pass early

The goal is the best product at the deadline, not the first pass. When `P done` fails only on
the deadline, add the next most valuable improvement from `GOALCUP.md`'s "not yet" list with `P task add`, and
build it with its own tests. Below 12 hours, polish and document. In the last hour, push, then `P done`.

## Cost and limits

Inline first, at most 3 agents at once, cheapest tier that can finish (`cost`). A usage limit is not a
reason to stop: shrink to one agent and push what works before the limit hits. If it does hit, the session may
stay idle until the owner types "keep going"; then run `P status` and go on from the open tasks.
