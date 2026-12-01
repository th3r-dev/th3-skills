# The three test tiers

A Roblox project that tests only by clicking Play tests almost nothing, serially, on one machine.
Push work down to the cheapest tier that can hold it.

## Tier 1 — Lune. Pure rules, no engine.

Lune runs Luau outside Roblox, so anything that never touches `game` is testable in milliseconds,
free, on every commit, in parallel.

What belongs here: levelling and pacing, the wallet and prices, gear tiers, height and climb rules,
the goal picker, save-field shaping and migration, and **every remote payload validator** — fed
hostile input: wrong types, NaN, infinity, fractional, negative, missing and extra fields.

This tier is a design constraint, not just a tool. Logic that reaches for `game`, a clock or a
`task.wait` cannot be tested here, so rules modules take their inputs as arguments and return
values. If almost nothing in a project is reachable from tier 1, the project has chosen tier 3 for
everything.

## Tier 2 — Open Cloud Luau Execution. A real DataModel, headless.

Roblox runs a Luau script against a published place on its own servers and returns the logs. It
exists for exactly this: automated testing, configuration and procedural generation, with the full
engine API and DataModel available. Roblox chose this over a headless Studio or a Studio CLI, so
there is no local equivalent to wait for.

- Auth is an API key in `x-api-key`, with the scope `universe.place.luau-execution-session:write`.
- **Verify the result, never the status code.** The API docs warn that a key without the required
  scope can return success without applying anything. A test that asserts on HTTP 200 passes while
  nothing ran.
- Rate limits are per API key owner and low (single digits per minute), so this is a **pre-merge
  gate, not a loop**. Tier 1 is the loop.
- Task scripts take a timeout parameter; set it rather than relying on a default.
- Test runners work here — TestEZ and jest-lua have both been bootstrapped through it — so tier 2
  can run a real suite, not just a smoke script.
- **Unverified, check before relying on it:** whether `DataStoreService` is available in this
  environment. Developers have asked for a mock store, implying it is not, but that is a forum
  question and not an answer. Until it is confirmed, keep save/load logic reachable from tier 1
  behind a fake store, which you want anyway.

What belongs here: streaming behaviour, replication order, the instance tree a build produced,
anything that needs a real DataModel, and the smoke test that the place still boots.

## Tier 3 — Studio MCP. Only what a person must see.

Studio's MCP server is built into Studio; the agent drives it to start play, read the output and
take a capture. It is slow, serial and needs Studio open on someone's machine, so it earns only
the things the other tiers cannot judge: rendering, real input, camera, UI at each viewport, and
the feel of a mechanic.

Rules for this tier: follow a written scenario step by step, report PASS/FAIL per step with the
console output, and attach the capture. A tier-3 step that could not run is **NOT ASSESSED** by
name — never a silent pass, and never summarised as "looks right".

## Where a test goes

| The question | Tier |
|---|---|
| Does selling 3 orbs pay the right gold? | 1 |
| Does the validator reject `count = NaN`? | 1 |
| Does the place still boot after this PR? | 2 |
| Is the route actually on the ground the bake produced? | 2 |
| Does the grip wall feel climbable? | 3 |
| Does the HUD fit a phone's safe insets? | 3 |

Measure what the engine produced, in the engine — a test that measures the plan passes while the
game is broken.
