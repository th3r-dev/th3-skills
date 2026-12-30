# Bench: `plans` on a billing app

Evidence for [PR #176](https://github.com/th3r-dev/th3-skills/pull/176). This branch is not meant to be merged.

`/plans` got one prompt: a cross-platform billing app that reads QR codes and slips on the client, saves to a server,
exports Excel and PDF, and costs as little as possible to run. The run used the skill as of `19b46fc`; the gate in
`ddab331` was then tried on the finished plan.

| File | What it is |
|---|---|
| [REPORT.md](REPORT.md) | The report the skill wrote: tasks, results, decisions |
| [SRS.md](SRS.md), [TEST_PLAN.md](TEST_PLAN.md), [flow.md](flow.md) | What it planned |
| [qa/](qa/) | Screenshots, the exported files, raw results and the evidence check |
| [gate.txt](gate.txt) | `track.py close` before and after the labels were corrected |

All slips are generated and all names are made up. Nothing was tried on a real slip, on a real phone or online.
After the first close, results were renamed to test plan case ids, the examples of TS_009 and TS_011 were changed to
what was run, and TS_017 to TS_019 were added after the build.
