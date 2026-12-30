## Test plan

| Case | Requirement | Scenario | Type | Example data | Expected |
|---|---|---|---|---|---|
| TS_001 | CR-1 | init without screens; an older plan | selftest | no `--screens` | init refuses; close names the `screens` command |
| TS_002 | CR-2 | close before, after and with a stale design check | selftest | rework plan | refused as NOT RUN, FAIL, OUT OF DATE; closes on PASS |
| TS_003 | CR-3 | each fault alone in a passing folder | selftest | one missing width, low score, no reason, old bench | that fault is named and the verdict is FAIL |
| TS_004 | CR-4 | rework with and without the old bench | selftest | no `before/` | FAIL naming the old screens |
| TS_005 | CR-5 | design picked by the agent, scored by the author, check skipped | selftest | `approved: assumed` | three lines at the top of the report |
| TS_006 | CR-6 | `none` with a screenshot in the results | selftest | one png | refused |
| TS_007 | CR-7 | a product plan from a poc | selftest | poc with new screens | `same` refused, `new` accepted and linked |
| TS_008 | CR-8 | visual change routing | read | three files | each one names `design` |
| TS_009 | CR-2 | the billing app as it closed | real run | bench plan | refused, 13 system findings listed |
| TS_010 | CR-2 | the billing app after the rework | real run | bench plan | closes, with before and after |
| TS_011 | KEEP-1 | plan without screens | selftest | `--screens none` | closes as before |
| TS_012 | KEEP-2 | tests can't run | selftest | `--no-tests` | closes, reason in the report |
| TS_013 | KEEP-3 | design scripts | selftest | none | same selftests pass, files unchanged |
| TS_014 | CR-9 | a poc that worked; an old closed plan | selftest | poc with new screens | `DESIGN NEXT` printed, `add` refused, old plan flagged |
