# Coverage-led audit (Cloudflare security-audit methodology)

Source: [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill),
the single-repo skill that seeded Cloudflare's vulnerability-discovery harness
([blog](https://blog.cloudflare.com/build-your-own-vulnerability-harness)).

This is the method to use when the job is "audit this target properly", as opposed to
"run a scanner". The difference is that every unit of the codebase/attack surface is
accounted for in a ledger, and no candidate is confirmed by the same agent that found it.

## Why it matters more than tooling

A scan tells you what a signature matched. A coverage-led audit tells you what has and has
not been examined, and makes the second list empty before you claim the first is complete.
On a mature program that difference is the whole game: the bugs that survive are in the
places the tooling never looks.

## The six phases

| Phase | Output | Rule |
|---|---|---|
| 1. Reconnaissance | `architecture.md`, `coverage-ledger.json` | Map architecture, trust boundaries, input surfaces, and enumerate deterministic coverage units. No hunting yet. |
| 2. Coverage-led hunting | hunter notes per ledger unit | Assign isolated hunters **from ledger units**, record what each checked. Coverage critics then look for gaps, not for bugs. |
| 3. Candidate validation | per-candidate verdicts | Every unique candidate goes to a **fresh verifier that tries to disprove it**. The finder never grades its own work. |
| 4. Structured output | `findings.json` validated against `report-schema.json` | Three states only: `confirmed`, `needs_validation`, `rejected`. No prose-only findings. |
| 5. Independent record verification | verified `findings.json` | Fresh agents verify final source claims. A material replacement needs another independent verifier. |
| 6. Target-neutral reporting | `REPORT.md` | Derive the report from verified records; the report adds no new claims. |

## How to run it in this skill

1. Build the ledger before touching the target. A unit is a thing that can be examined and
   marked done: an endpoint, a parameter class, an auth boundary, a form, a background job.
2. For a web engagement, derive ledger units from the API spec and the route inventory,
   not from the scanner. `ocm-api-gateway-inventory`-style decorator/DTO reading is the
   model: enumerate from source-of-truth, then verify each entry once.
3. Every ledger unit ends as `checked` (with what was tried), `candidate` (with a finding
   id), or `out-of-scope` (with the reason). "Not looked at" must not exist at the end.
4. Only then run the validation phase. A candidate without a reproducer is `rejected`, and
   that is a successful outcome — it is evidence, not a failure.

## What maps onto our workflow

| Cloudflare phase | Our artefact |
|---|---|
| `coverage-ledger.json` | the phase/coverage table in `HUNTING-PLAN.md` and `FINDINGS-LOG.md` |
| candidate validation | "reproduce twice, clean session" in [`evidence-report.md`](evidence-report.md) |
| `findings.json` states | the L-numbered leads in a findings log: confirmed / rejected |
| target-neutral `REPORT.md` | the fix ticket in [`evidence-report.md`](evidence-report.md) — no new claims at report time |

## Non-negotiables

- The finder is never the verifier. If one agent both found and confirmed it, it is
  `needs_validation`, not `confirmed`.
- Coverage beats depth early: a shallow pass over every unit, then depth on the candidates.
  Deep-diving one endpoint while ten are unexamined is how audits miss the real bug.
- Report time adds nothing. If a claim is not in the verified records, it does not appear in
  `REPORT.md`.
