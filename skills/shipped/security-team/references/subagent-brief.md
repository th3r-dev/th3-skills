# Subagent brief template (pentest tasks)

A subagent does not share this conversation's context. In offensive security a vague brief is
not just inefficient — it is a safety defect: a subagent that is not told its authorization
boundary may test a host that is out of scope, or claim a finding it never reproduced.

This is the brief shape that works. Copy it, fill the angle brackets, delete nothing.

## The eight blocks

| # | Block | Why it must be explicit |
|---|---|---|
| 1 | **Read first** | Names the exact files the agent must load before acting. Without it the agent improvises a methodology. |
| 2 | **The question to resolve** | One sentence, answerable. "Find vulnerabilities" is not answerable; "does endpoint X leak another user's data" is. |
| 3 | **Scope** | Exact hosts/paths. The authorization boundary is not inferable from the task. |
| 4 | **Forbidden** | Restates the scope file's exclusions so the agent cannot "helpfully" cross them. |
| 5 | **Job** | Numbered steps, ordered, no open-ended exploration. |
| 6 | **Deliverables** | Exact file paths it may write, and nothing else. |
| 7 | **Style rules** | Evidence over claims, no fabrication, "no finding" is a valid result. |
| 8 | **Done is checked by** | Machine-checkable finish line. An agent with no finish line loops. |

Blocks 1, 6 and 8 are the ones people skip, and the ones that decide whether the output is
usable.

## Template

```text
You are running an authorised security assessment for <system / engagement>.
Work from <repo root>.

STEP 0 — READ FIRST (mandatory):
- <skill or reference path>
- <method reference, e.g. references/cloudflare-audit.md>
- <scope / authorization file>

QUESTION TO RESOLVE: "<one answerable sentence>"

SCOPE — strictly limited:
- Target: <host / path / component> only.
- <how it was determined to be in scope>
- <request constraints: method, rate, serial vs parallel>

FORBIDDEN: <DoS, social engineering, writes, exfiltration, anything outside the target>.
Any host not named above is out of scope — do not test it, do not report it.

YOUR JOB:
1. <build artefact: ledger / inventory / map>
2. <check each unit with the minimum request>
3. <judge criteria: what counts as a finding and what does not>
4. Try to DISPROVE each candidate before calling it a finding. Anything you cannot
   disprove is needs_validation, not confirmed.

DELIVERABLES — write ONLY inside <dir>/:
- <path> — <format, required contents>
- <path> — <format, required contents>

STYLE RULES:
- Evidence over claims; every statement about the target carries the request that produced it.
- Never claim a vulnerability you did not reproduce. "No finding" is a valid, expected result.
- Do not modify anything outside <dir>/. No git commit. Do not invent endpoints or responses.

DONE IS CHECKED BY: <artefact parses / exists>; <counts match>; `git status --porcelain`
shows no changes outside <dir>/. State those checks in your final answer.
```

## Model tier

Route by what the agent has to do, not by how important the engagement is
(see [`../../../shipped/agent-kit/cost/SKILL.md`](../../../shipped/agent-kit/cost/SKILL.md)):

| Work | Tier |
|---|---|
| read files, inventory endpoints, collect facts | cheapest |
| bounded change to a script or manifest, with a check | mid |
| design a methodology, judge severity, write a report | strongest / do it inline |

If a spawn fails immediately with no message, check the provider before blaming the brief.
The usual cause is **quota**, not routing: a provider whose request/token quota is exhausted
rejects the spawn before it does anything, so no error text ever reaches you. Order of checks:

1. **Quota** — was the same provider already used heavily this session (a fleet, a long
   agent, a big context)? The failure surfaces as an instant, silent death.
2. **Route** — the provider/model id may not be authorised for children even though it lists.
3. **Task** — only then suspect the brief.

Retry once on a different provider that has quota; if no such provider exists, do the work
inline. Do not burn spawns re-testing a route you already know is exhausted, and do not
record "the model can't do this task" when the real cause was a quota wall.

## Parallel agents

- **Disjoint write scopes.** Two agents writing the same directory overwrite each other
  silently. One directory each, stated in the brief.
- **The finder is never the verifier.** If agent A hunts, agent B validates. A finding that
  one agent both produced and confirmed is `needs_validation`.
- **Budget the requests across agents.** Two agents each doing "1 req/s" against the same
  host is 2 req/s. Say so in the brief when agents share a target.

## Failure modes this template prevents

| Symptom | Missing block |
|---|---|
| Agent reports a scanner banner as a vulnerability | 3 (judge criteria), 7 (evidence over claims) |
| Agent tests an unlisted subdomain | 3 (scope), 4 (forbidden) |
| Agent loops for 20 minutes and writes nothing | 8 (finish line) |
| Two agents clobber each other's report | 6 (exact paths) |
| Agent "confirms" something it only guessed | 5 step 4 (disprove), parallel rules |
| Agent dies instantly, silently, writes nothing | **provider quota**, not the brief — check quota before re-spawning |
