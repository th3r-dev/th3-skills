---
name: plans-poc-spec-driven-builder
description: >-
  The engine behind plans: takes a request from a spec to a tested result without stopping for clarification. Works for
  a proof of concept, for a large request (the riskiest idea proven first, the rest split into subtasks) and for a
  change to a shipped feature (a change spec first). Steps: (0) sort the request, ask once about a ticket, open the
  plan in work/plans/<slug>/; (1) research; (2) write the SRS or the change spec; (2.2) pressure-test it with a
  five-advisor council; (2.4) for a product made from a PoC or a system that grows, system design first; (2.5) split it
  into tasks, and file a ticket only if the user wants one; (3) design the test
  cases with qa before any code; (4) build until they pass; (5) check the evidence and write the report; (6) with a
  ticket, push and open a PR. Works on any language or framework. Use whenever the user wants to "build a PoC", "prove
  this works", "build this from scratch", "design then build", "split this into subtasks" or "write a spec for this
  change", even if they only describe the idea informally.
---

# PoC Spec-Driven Builder

Turns a loosely described request into a working, evidence-backed result: sort → research → spec → council → system design (for a product or a system that grows) → tasks → test cases → build → evidence → report, run end-to-end without interrupting the user for clarification. Ambiguity is resolved by making the most reasonable assumption and logging it; the few choices that are the user's to make are asked once, below.

Specs and tests are the source of truth the agent builds *to*, not decisions made ad hoc while writing code. A result only proves something if what it proves was written down first.

Everything a run writes about itself lives in one folder, `work/plans/<slug>/`, called **P** below: `REPORT.md`, `track.json`, the spec, the test plan and `qa/`. A second plan never overwrites the first. **T** is `uv run --script <plans>/scripts/track.py`; its commands are in [the router](../SKILL.md#tracking).

Stack-agnostic by design: Step 1 always researches the conventions of whatever language/framework the target repo actually uses (Rust, TypeScript, Python, Go, Dioxus, Next.js, …) — nothing here assumes a particular stack. What's fixed is the *process* (spec → tasks → tests → build → report), not the technology.

## Core principle: never block on questions

Default behavior for this skill is autonomous execution. When something is unspecified:
1. Pick the most conventional, lowest-risk, industry-standard choice for that domain.
2. Write it into the spec's **Assumptions** section with a one-line rationale.
3. Keep going.

Some questions come before this rule starts, in one message or [on a page](../SKILL.md#asking-on-a-page): whether the user wants a ticket (Step 0.5); for a product
made from a PoC or a system that grows, the [setup questions](../../software-engineer/system-design/SKILL.md#setup-questions),
each with a recommendation; and, for any other build with screens and no approved design system, the design direction
([design system first](../../design/core/references/design-system.md); a small tool takes its
[short way](../../design/core/references/design-system.md#a-small-tool-takes-the-short-way)). The same builds get one
more message before their first build task: the main architecture choices (Step 2.4), with the design direction after
them. Approving the setup questions doesn't approve the architecture. No answer possible (a run told not to wait): take the recommendation, record it as `assumed`, and say so at the
top of the report.

Only break this rule if the user's message contains an explicit, irreversible constraint that's actually contradictory (e.g., they named two mutually exclusive databases) — then state the conflict plainly and pick one anyway, noting it's an assumption to revisit, rather than stopping.

## Workflow

### Step 0 — Sort the request
Restate it as: what capability is wanted, for whom, and what's explicitly out of scope. Then pick the kind:

- **`poc`**: proves ONE core technical uncertainty, not a full product. Other unproven ideas in the request go under "not in scope".
- **`large`**: the request bundles several parts that could ship and be checked on their own. Find the riskiest, most load-bearing idea, the one that would sink the rest if it failed. It becomes task 1, worked exactly like a `poc`. The other parts become subtasks in Step 2.5 instead of being left out.
- **`change`**: the behaviour already exists and users have it. Step 2 writes `CHANGE.md` instead of an SRS.

A request that is both large and a change is `large`, with a `CHANGE.md` for each shipped feature it alters, named `CHANGE-<feature>.md`.

A `poc` the user wants to keep is a new `large` plan `--from` it, never a `change` on a copy of it. Say too whether the system **grows** (a part, stored data, sign-in or roles, deployment or new sections) or stays the `same`; the size of the request doesn't decide that. A throwaway `poc` answers `same`.

### Step 0.5 — Ask about the ticket, open the plan
1. Ask once, together with the design question if there is one: *"Do you want a ticket for this? If not, I'll track it in `work/plans/<slug>/REPORT.md` in this project."* Skip it when the user already said, or when another skill started this one. No answer possible means no ticket.
2. **No ticket (default):** run `scripts/check_prereqs.sh`. It needs `uv` only; git is used when it's there.
3. **Ticket:** run `scripts/check_prereqs.sh --github`, and pick the tracker: the one the user named, else Jira or Monday.com when its MCP tools are connected, else GitHub Issues. If the check fails, don't stop the work: carry on without a ticket, tell the user the one command that fixes it, and put it in the report with `T note`.
4. Open the plan: `T init <slug> --title "<what>" --kind <kind> --screens <none|same|new|rework> --system <same|grows> --goal "<done means>"`, with `--from <the poc's plan folder>` when it turns a closed `poc`, or a `large` plan built as a proof, into a product. Run that in the product's own new folder; a slug works only inside the poc's project. The screens answer is explained in [the router](../SKILL.md#screens-are-designed-not-only-built). `<slug>` is short kebab-case, such as `csv-export`.
5. No ticket and inside a git repo: run `scripts/ensure_branches.sh --local <slug>`. It stays on a feature branch you are already on, else cuts `feat/<slug>` from the current branch, and never pushes. With a ticket, the branch waits for Step 2.5.

### Step 1 — Research best practices
Before designing anything, research the domain the idea lives in:
- Search for established patterns, common pitfalls, and reference architectures for this category of problem (e.g., "real-time collaboration conflict resolution," "OAuth device-code flow," "vector search reranking").
- Identify the standard/boring technology choices for this stack unless the user specified otherwise — PoCs should use mature, well-documented tools, not novel ones, because the goal is to isolate risk in the *idea*, not in unfamiliar tooling. Check a candidate with [the stack checks](../../software-engineer/system-design/references/stack.md).
- Note any known failure modes or gotchas specific to this kind of system; these become edge-case test cases in Step 3.

Keep this research proportional — a few searches for a small PoC, more for something with real architectural uncertainty. Summarize findings in 3-6 bullet points; this becomes the "Background / Prior Art" section of the SRS.

### Step 2 — Write the spec (before any code)

**A `change`:** copy [`../templates/CHANGE.md`](../templates/CHANGE.md) to `P/CHANGE.md` and fill every section. Read the code and run the feature before writing "Today": a change spec built on a guess about current behaviour breaks what it didn't know about. `CR-n` rows are its requirements and `KEEP-n` rows are what must survive; both get tests. "None" is a fine answer in a section, an empty one isn't. After the change ships, set `Status: shipped` and bring the feature's original spec up to date, if it has one.

**A `poc` or `large`:** produce a lightweight Software Requirements Specification, `P/SRS.md`. For `large`, give the riskiest idea the full detail, and each other part its own FRs and a line in §2 saying what it covers and what it depends on.
 Keep it tight — a PoC spec is a page or two, not an enterprise document. Required sections:

```markdown
# SRS: <project name>

## 1. Purpose
One paragraph: what technical question this answers, and why it's uncertain enough to need proving.

## 2. Scope
- In scope: the specific capability being demonstrated
- Out of scope: everything adjacent that this PoC deliberately does not attempt

## 3. Background / Prior Art
Bullet points from Step 1's research — patterns used, tools chosen, why.

## 4. Functional Requirements
Numbered, testable, one behavior each:
- FR-1: <system> shall <specific behavior> when <condition>
- FR-2: ...
Every requirement must be phrased so a test can pass or fail against it. Reject vague ones ("shall be user-friendly") — rewrite until measurable.

### Where values come from
| Value | Source at run time | Default |
|---|---|---|
Every value that can differ between runs, machines, clients or releases, and every list that can grow. For each list, add an FR: "adding one more <item> shall need only a data change".

## 5. Non-Functional Requirements
Only the ones that matter for THIS PoC's core question (performance, data volume, latency, concurrency, security boundary). Skip categories that aren't relevant — don't pad.

### Running cost
Only when the request names a cost, or the work runs on something metered or capped (a free tier, an API quota, a paid model). One row per action that uses it, and an NFR for the total: "NFR-n: at <size>, with a year of data stored, <system> shall use under <x>% of <limit>".
| Action | Times a day at the expected size | Uses each time, with a year of data stored | A day | Limit |
|---|---|---|---|---|

## 6. Assumptions
Every unspecified decision made autonomously, with a one-line rationale. This is the log of everything that wasn't asked about.

## 7. Success Criteria
The concrete, binary condition(s) under which this PoC is considered to have proven (or disproven) the idea.

## 8. Council Review
Filled in by Step 2.2: agrees / clashes / blind spots / verdict / first move.
```

Fundamentals to hold to while writing this, regardless of domain:
- Every requirement is falsifiable — if you can't imagine a test failing it, rewrite it.
- Prefer fewer, sharper requirements over broad coverage — a PoC that nails the risky 20% beats one that shallowly covers 100%.
- State success criteria before any design decisions that could bias what "success" means later.

### Step 2.2 — Council the SRS
Before the spec is split into tasks or tested, put it in front of a council: five subagents, each with one opposed lens (Contrarian, First Principles, Expansionist, Outsider, Executor), write a short critique in parallel; five more review those critiques blind (shuffled, labelled A–E); then you, as chairman, decide, **edit the SRS to match**, log each accepted or rejected change in §6, and write the verdict into §8. Personas, brief templates, model tiers and the no-subagent fallback are in [`references/council.md`](references/council.md); read it before running this step.

This never asks the user anything: the council stands in for the clarifying question. If it shows the PoC can't fail as written, rewrite §1 and §7 before Step 2.5.

A `change` gets the council when it touches stored data, money, permissions, or an API or file other systems read. Otherwise go through the five lenses yourself, inline, and log what they changed in §9 Assumptions.

### Step 2.4 — Design the system (a product from a PoC, or a system that grows)
For a plan opened with `--from` or `--system grows`, and a `large` plan with `new` screens: read [`system-design`](../../software-engineer/system-design/SKILL.md) and do its steps 1 to 6 before Step 2.5: what the PoC proved, the setup answers, `P/ARCHITECTURE.md`, its challenge by a reader who didn't write it, the user's approval, then the design system and `P/design/flow.md`. A spec council doesn't stand in for that challenge. A `large` plan without `--from` proves its riskiest idea as task 1 first and designs the system right after. `track.py` refuses to start a build task, and to close, until the architecture passes.

### Step 2.5 — Split it into tasks
Add every task to the plan before building: `T add <slug> "<task>" --check "<how done is checked>" --after <ids> --covers <FR ids>`.

- **`large`: task 1 is the riskiest idea.** `track.py` lets nothing else start until it is done. If it fails, stop there: `T block` it with what was learned, and report. Don't build the rest on an idea that didn't hold.
- **With an `ARCHITECTURE.md`, tasks follow its parts**, the walking skeleton first (in a `--from` plan it is task 1: the PoC already proved the idea). No task copies the PoC over.
- **Each task is one slice that works on its own** and can be checked: a screen with its data, not "the database layer". If its check needs an "and", it's two tasks. A `poc` or a small `change` often has two or three; don't pad.
- **`--check` is something to run or look at**, with the result that means yes.
- **`--after` only where the work really depends on it.** Tasks that don't can run at the same time.
- Every FR, NFR, CR and KEEP is covered by at least one task; `T close` names the ones that aren't.

**With a ticket**, also:
1. Create one ticket in the chosen tracker (`createJiraIssue`, `create_item`, or `gh issue create`), titled after the plan, body = the spec's purpose and scope (`CHANGE.md`: §1 and §3). One ticket for the whole request; the subtasks stay in the report unless the user asks for a ticket each.
2. Record its identifier exactly as the tracker returns it: `T ticket <slug> <TICKET-ID>`.
3. Run `scripts/ensure_branches.sh <TICKET-ID> <slug>`. It creates `dev` off the default branch if there is none (pushing it), then cuts `feat/<TICKET-ID>-<slug>` off `dev`, and refuses if that branch already exists.

If ticket creation fails (auth expired, tracker down), don't let that block the work: `T note` it, run `scripts/ensure_branches.sh --local <slug>`, and carry on as if there were no ticket.

### Step 2.7 — Design the screens (`new` or `rework`)
Read [`design core`](../../design/core/SKILL.md#build-from-a-short-prompt) and do its steps 0 to 5 before any screen code: inventory, facts, references, directions, the user's pick, the glance plan. A plan that adds screens or sections writes their user flow to `P/design/flow.md` first. `T start` refuses a build task on new or reworked screens without an approved `design/system.toon`, and on new screens or sections without that flow. In a rework, bench the old screens first with `glance.py --out P/design/before`, one address per state; screens behind a sign-in are served with sample data, and `T close` refuses a rework without that bench. After the build come its steps 6 to 8, with their results in `P/design/`. A `poc` skips this: its screens are throwaway, and the report says so. Once the poc works and the user keeps it, open the product plan with `--from`, design the system (Step 2.4), and follow [product design](../../design/core/references/product-design.md): decisions, flow, look and ready-made parts, brand, cover page, then the screens.

### Step 3 — Design the tests with qa (still before implementation)
Read [`qa test-design`](../../software-engineer/qa/test-design/SKILL.md) and write the cases in `P/TEST_PLAN.md`, at least one per requirement, before writing implementation code. Prefer real executable tests over a prose plan when the stack is clear; the plan then names them.

```markdown
## Test plan

| Case | Requirement | Scenario | Type | Example data | Expected |
|------|-------------|----------|------|--------------|----------|
| TS_001 | FR-1 | Happy path: ... | unit/integration/screen | ... | <the text, value, row or file that shows> |
| TS_002 | FR-1 | Edge case: ... | unit | ... | ... |
| TS_003 | KEEP-1 | Still works as before: ... | screen | ... | ... |
```

**Expected is what a person could see**: the text on screen, the value, the row, the content of the file. "Test passes" or "HTTP 200" proves a tool ran, and `verify_evidence.py` rejects it.

When the feature has states, or conditions that combine, also write the model as `P/<slug>.toon` and run `coverage.py P/<slug>.toon --out P/gaps.md` (qa test-design). Exit 1 means a case is missing: add it. Exit 2 means questions are still open: settle them as assumptions in the spec.

Coverage rules:
- Every FR and CR gets at least a happy-path test AND at least one edge/failure-path test (empty input, boundary value, invalid state, concurrent access — whichever apply).
- Pull edge cases from Step 1's "known failure modes" research, not just from imagination.
- Every NFR gets a test (e.g., a latency budget gets a timed test, not just a comment).
- A running-cost NFR is measured with a year of data stored, counting what the limit counts: rows read, tokens, bytes. An empty store hides what grows with the data, such as a list that reloads every record after each save.
- Every KEEP row gets a regression test, run once **before** the change to show it passes today. One that fails before you touch anything is a wrong "Today" or an existing bug: fix the spec, or report the bug.
- Requirements with no corresponding test are a spec bug — go back and add the test, don't skip it.
- If the stack supports it, write these as actual runnable test files (pytest/jest/etc.) in a `tests/` directory so Step 4 has something to run against, not just prose to eyeball.

### Step 4 — Build to the tests, task by task
Take the next task from `T next <slug>`, `T start` it, build it, run its check, then `T finish` it with what the check showed. One task at a time inline; independent ones may go to agents by [`agent-kit cost`](../../agent-kit/cost/SKILL.md)'s rules, with the main session keeping the plan. Stuck twice on the same check: `T block` it with the reason and take the next one that can start. Commit per finished task when the project uses git.

Write the code with [`flow-coder`](../../software-engineer/flow-coder/SKILL.md): read it now, and write `flow.md` before any code. Its data table is the spec's "Where values come from", and its cases are the Step 3 test plan, so link to them instead of writing them twice. Its Phase 3 proof applies here too. No comments in the code.

Implement the minimum code that satisfies the task's cases. With an `ARCHITECTURE.md`, code goes into the part that owns the requirement, and a PoC file comes over only when the file lists it. A need for a part, stored data, sign-in or roles, or a deployment it doesn't have: `T system <slug> grows --why "<what>"`, update the architecture, ask about what is new, then build. Infrastructure and deployment go through [`devops`](../../software-engineer/devops/SKILL.md). Do not add functionality that isn't backed by a requirement in the spec. If mid-build you discover the spec was wrong or incomplete, update the spec, `TEST_PLAN.md` and the tasks first, then continue — the spec stays the source of truth, not an artifact you drift away from.

Run the test suite after every task, not only at the end: a finished task that a later one broke gets `T reopen`.

### Step 5 — Check the evidence, write the report
Read [`qa evidence`](../../software-engineer/qa/evidence/SKILL.md). The report's test section comes from its files:

1. `P/qa/claims.txt`: one requirement id per line (`FR-1`, `NFR-1`, `CR-2`, `KEEP-1`).
2. `P/qa/results.csv`: one row per case, with columns `step,title,kind,claim,status,expected,actual,said,screenshot,data`. A `results.toon` with the same fields works too, and is the one read when both exist. `step` is the case id from `TEST_PLAN.md` (`TS_003`, or `TS_003-2` for a second row of it), `claim` the requirement that case has there, `status` PASS / FAIL / BLOCKED, `said` the result in plain words. Every feature case has evidence: a screenshot, or for work with no screen the captured output, response or file in `data`. Both are paths inside `P/qa/`.
3. From the project root: `uv run --script <qa>/evidence/scripts/verify_evidence.py P/qa --claims P/qa/claims.txt`. It writes `P/qa/verify.md`. Read back the screenshots it asks for, and fix what it fails. A real failure stays FAIL.
4. `T close <slug>`. It exits 0 only when every task is closed, every requirement in a finished task's `--covers` has a passing case, the results match `TEST_PLAN.md`, every requirement in the spec has a task, new or reworked screens have a passing design check (`verify_design.py`), and the evidence check says PASS with no file it judged changed since. Both checks record a hash of those files: after a change, run the check again; a fresh clone needs no rerun. When a result and the test plan disagree, look at what the case really checks and correct the one that is wrong; don't copy one onto the other to get past the gate. Work that truly can't be tested here (a real device, a third party) closes with `--no-tests "<why>"`, which the report shows. For a `large` plan do 1 to 3 for task 1 before starting the rest, then add the other cases as they are built.

`REPORT.md` now has the tasks, the test results and the decisions. An `.xlsx` for a customer or a QA team is extra, only when asked: qa's `make_qa_report.py` reads its own layout (`index.csv` plus a `steps.csv` per case), so write those from `results.csv` first.

Then tell the user, result first:
- Whether "done means" was met: answer the actual question, don't just say "done".
- Pass or fail per requirement, and anything blocked or dropped.
- For `new` and `rework`: who picked the design and who scored it, with a before and after picture.
- The assumptions, since these are the decisions they may want to overturn.
- With an architecture: who approved it, who challenged it, and the setup answers that were assumed.
- What isn't proven, and what a next step would need.
- After a `poc` that worked: its code is evidence, and keeping it means a new plan in a new folder, system design first. With screens, say they aren't designed yet (`T close` prints the command).
- Where the report is and, without a ticket, which local branch holds the work.

### Step 6 — Ship it (only with a ticket)
Without a ticket the work ends at Step 5: nothing is pushed. When the user then asks for a ticket or a PR, run `check_prereqs.sh --github` and do this step.

Once `T close` exits 0:

1. Commit what isn't committed yet on the `feat/<TICKET-ID>-<slug>` branch, with `P` included unless the project ignores `work/`.
2. Push the branch: `git push -u origin feat/<TICKET-ID>-<slug>`.
3. Open the PR against `dev` (not `main`: features land on `dev` first): `gh pr create --base dev --title "feat: <TICKET-ID>-<what the feature does>" --body "<what was asked, the result per requirement, what is still open>"`. If the tracker is GitHub Issues, start the body with `Closes #<TICKET-ID>` so merging the PR closes the ticket. Jira and Monday.com have no such link, so name the ticket ID in the body.

## Fundamentals checklist (apply throughout, not just at the end)

- **One core uncertainty per PoC.** Three unproven things are a `large` plan: the riskiest first, the others as their own tasks.
- **PoC code is evidence, not the codebase.** Requirements, tests, fixtures, measurements and lessons carry over; a file moves only when the architecture lists it.
- **Architecture before build** for a product or a system that grows, challenged by someone who didn't write it and approved by the user.
- **Boring technology by default.** Novelty is a variable to control for, not to introduce, unless the novel tool IS the thing being proven.
- **Spec before code, tests before implementation.** Never write implementation logic before the corresponding requirement and test exist on paper.
- **Data, not hardcoded values.** One more item of any list is a data change, never new code.
- **Assumptions are logged, not silent.** A reader of the spec should be able to find every place Claude guessed instead of being told.
- **Small and disposable, for a `poc` only.** The code of a `change`, and of a `large` plan after task 1, is real and stays. PoC code optimizes for answering the question fast and clearly, not for production hardening, unless an NFR explicitly says otherwise.
- **The spec survives a council before tests are built on it.** A blind-reviewed critique is cheaper than a test suite written to the wrong spec.
- **Falsifiable success.** If there's no way the PoC could have failed, it didn't prove anything.
- **No PR without a closed plan.** Step 6 only runs after `T close` exits 0: an open PR is a claim the work is real, so it must follow verification, never substitute for it.
