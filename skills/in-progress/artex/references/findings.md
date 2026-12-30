# Findings, evidence and retests

A finding has **four separate axes** — do not conflate them — plus the proof level.

## Severity

`critical` | `high` | `medium` | `low`.

## Triage status

`status` is the human disposition. Editable in bulk (`POST /api/exploration/findings/bulk-status`)
or by the `set_finding_status` platform tool.

| Value | Meaning |
|---|---|
| `pending` | not triaged yet |
| `in_progress` | being worked |
| `confirmed` | the team accepts it as real |
| `resolved` | a fix is in place (not yet re-tested) |
| `fixed` | retest confirmed it is gone |
| `false_positive` | claimed vuln that does not hold |
| `ignored` | not worth acting on |
| `duplicate` | same issue as another finding |
| `risk_accepted` | known and accepted |

## Report state

`report_state` is the workflow stage, not a verdict: `none` | `submitted` | `accepted` |
`rejected` | `duplicate` (`POST /api/exploration/findings/bulk-report-state`).

## Verification and POE

`verification_status` is the machine-checked S1 proof:

| Value | Meaning |
|---|---|
| `verified` | POE ≥ 3 **and** verbatim quotes from a bound proof/verification response |
| `unverified` | evidence is not enough (normal for a lead) |
| `blocked` | the test could not complete |
| `not_assessed` | not checked |
| `false_positive` | the automated check contradicts the claim |

**POE level** (`poe_level`, Proof of Exploitation, 0–4):

| Level | What it is |
|---|---|
| 0 | none declared |
| 1 | error, timing or response variation |
| 2 | structural manipulation (boolean, UNION, parser difference) |
| 3 | **actual data extracted — the minimum for `verified`** |
| 4 | critical impact (admin credentials, code execution) |

## Evidence quotes

`update_finding_report` takes `poe_level` and `evidence_quotes`. The rules:

- each quote must be an **exact line copied from a bound proof or verification response body**,
  read with `get_finding_traffic` — never from memory or from the report text;
- the server checks each quote verbatim after whitespace normalisation;
- if the proof cannot be quoted, omit the quotes and the finding stays `unverified` — that is
  acceptable and honest; do not raise `poe_level` to earn a `verified` status.

Proof is bound to the finding via `bind_finding_traffic` (`finding_traffic`); raw traffic
retention can prune recordings, evidence copies are kept separately. `evidence_version` /
`report_evidence_version` / `report_stale` flags on the finding tell you whether the report
matches the latest bound evidence.

## Reading evidence in the UI

- **Findings** (sidebar and task tab): list with severity, status, POE, verification badge.
- Finding detail: report, bound traffic, quotes; `GET /api/exploration/findings/{id}` returns the
  report (lists omit it).
- **Traffic** page: replay the recorded request; `POST /api/traffic/replay`.
- **Deepen** (`POST /api/exploration/findings/{id}/deepen`): ask for more exploitation depth.
- **Lineage** (`GET /api/exploration/findings/{id}/lineage`): what led to the finding.

## Retests

A retester re-runs the proof. Verdict codes: `reproduced` | `fixed` | `inconclusive`
(UI: Still reproducible / Fixed / Cannot confirm).

- `GET  /api/exploration/findings/{id}/retests`
- `POST /api/exploration/findings/{id}/retests`
- `GET  /api/exploration/findings/retests/active`

A `fixed` verdict can move the finding's status to `fixed`. A retest verdict alone is **not**
S1 proof; the evidence of the original finding still has to satisfy the quote rule above.

## Related agent tools

`report_finding`, `update_finding_report`, `bind_finding_traffic`, `get_finding_traffic`,
`list_findings`, `list_task_findings`, `set_finding_status` (platform), `delete_assets_by_host`
(platform).
