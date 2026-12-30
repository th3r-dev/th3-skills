# Plans can't close a UI nobody designed

**Closed 2026-12-30 20:08**

|  |  |
|---|---|
| Kind | Change to a shipped feature |
| Done means | A plan with new or reworked screens closes only with a passing design check, and the report says when the user did not pick the design |
| Screens | None |
| Ticket | None, tracked here |
| Started | 2026-12-30 19:22 |
| Updated | 2026-12-30 20:08 |

## Tasks

| Task | What | Status | Covers | Done when | Result or reason | By |
|---|---|---|---|---|---|---|
| T1 | The design skill writes a design verdict from its own checks | Done | CR-3, CR-4, KEEP-3 | each fault alone turns the verdict to FAIL | 14 single faults each turn the verdict to FAIL with the fault named; a complete folder passes |  |
| T2 | Closing a plan needs that verdict when screens are new or reworked | Done | CR-1, CR-2, CR-5, CR-6, CR-7, KEEP-1, KEEP-2 | tracker selftest | Selftest covers each refusal and each line at the top of the report |  |
| T3 | Every route to a visual change goes through design | Done | CR-8 | router, flow-coder and the change template name it | Router, front door, flow-coder and change template all name design for a visual change |  |
| T4 | Billing app reworked through the new gate | Done | CR-2 | refused as it was, closes after the rework | Refused as it first closed (13 system findings, no bench, no scores); closes after the rework with a passing design check |  |
| T5 | A working poc hands over to design | Done | CR-9 | selftest, and the guides name it | Closing a poc prints the design step, add refuses to grow it, old plans are flagged |  |

## Test results

Evidence check: **PASS**

14 of 14 passed.

| Test | Requirement | What it checks | Result | What was seen | Evidence |
|---|---|---|---|---|---|
| TS_001 | CR-1 | A plan must say whether it has screens | pass | Both refusals come out as expected | [selftest.txt](<qa/selftest.txt>) |
| TS_002 | CR-2 | Design check before closing | pass | Refused in all three, closed on the pass | [selftest.txt](<qa/selftest.txt>) |
| TS_003 | CR-3 | Each fault alone | pass | Each single fault fails and is named | [selftest.txt](<qa/selftest.txt>) |
| TS_004 | CR-4 | Rework without the old bench | pass | FAIL, old screens named | [selftest.txt](<qa/selftest.txt>) |
| TS_005 | CR-5 | Who picked and who scored | pass | All three lines are there | [selftest.txt](<qa/selftest.txt>) |
| TS_006 | CR-6 | No screens, but a screenshot in the results | pass | Refused | [selftest.txt](<qa/selftest.txt>) |
| TS_007 | CR-7 | A product from a poc | pass | same refused, new linked | [selftest.txt](<qa/selftest.txt>) |
| TS_008 | CR-8 | Visual changes are sent to design | pass | All three name it | [routes.txt](<qa/routes.txt>) |
| TS_009 | CR-2 | The billing app as it closed | pass | Refused; 13 system findings, no page bench, no scores | [before.txt](<qa/before.txt>) |
| TS_010 | CR-2 | The billing app after the rework | pass | Design check and evidence check pass, plan closed | [after.txt](<qa/after.txt>) |
| TS_011 | KEEP-1 | A plan without screens | pass | Closed | [selftest.txt](<qa/selftest.txt>) |
| TS_012 | KEEP-2 | Tests can't run | pass | Closed, reason shown | [selftest.txt](<qa/selftest.txt>) |
| TS_013 | KEEP-3 | Design scripts unchanged | pass | 0 files changed, own checks pass | [selftest.txt](<qa/selftest.txt>) |
| TS_014 | CR-9 | A poc that worked | pass | Named, refused and flagged | [selftest.txt](<qa/selftest.txt>) |

## Documents

- [Change spec](CHANGE.md)
- [Test plan](TEST_PLAN.md)
- [Test evidence check](qa/verify.md)

## Decisions and history

- 2026-12-30 20:08: T5 done: Closing a poc prints the design step, add refuses to grow it, old plans are flagged
- 2026-12-30 20:08: T4 done: Refused as it first closed (13 system findings, no bench, no scores); closes after the rework with a passing design check
- 2026-12-30 20:08: Screens: none. scripts and guides only
- 2026-12-30 19:25: T3 done: Router, front door, flow-coder and change template all name design for a visual change
- 2026-12-30 19:25: T2 done: Selftest covers each refusal and each line at the top of the report
- 2026-12-30 19:23: T1 done: 14 single faults each turn the verdict to FAIL with the fault named; a complete folder passes

---

Written by `track.py` from `track.json`. Edits here are overwritten.
