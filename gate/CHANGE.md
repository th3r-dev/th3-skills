# Change: plans, design is checked before a plan closes

Status: draft

## 1. Why
An agent can skip the design skill and still close the plan. The billing bench did: evidence PASS, and `system.py` gives
13 findings on the same app.

## 2. Today
| Behaviour | Where it is seen | Source |
|---|---|---|
| `close` checks tasks, requirements and test evidence, never design | `track.py close` | `skills/shipped/plans/scripts/track.py`, `cmd_close` |
| A small visual change goes to `flow-coder`, which has no design step | router | `skills/shipped/plans/SKILL.md`, `flow-coder/SKILL.md` |
| A `poc` stops; no step takes it to a product | engine | `poc-spec-driven-builder/SKILL.md`, Step 0 |
| glance, critics and waivers are asked for in words only | design | `skills/shipped/design/core/SKILL.md`, steps 7 to 9 |

Original spec: none found

## 3. After the change
- CR-1: `init` shall require `--screens none|same|new|rework`, and `close` shall refuse a plan that has none recorded. Replaces: new
- CR-2: `close` shall refuse `new` and `rework` until the design check is PASS and newer than its inputs. Replaces: row 1
- CR-3: the design check shall fail on a `system.py` finding, a page-bench finding with no written reason, a missing width, a missing or low score, and a bench older than the styles. Replaces: row 4
- CR-4: the design check for a rework shall fail without a bench of the old screens. Replaces: new
- CR-5: the report shall say at the top when the user did not pick the design, when the author scored it, and when the check was skipped. Replaces: new
- CR-6: `close` shall refuse `none` when a result shows a screenshot. Replaces: new
- CR-7: `init --from <poc>` shall link the plan to a closed `poc`, and refuse `same` or `rework` when its screens were throwaway. Replaces: row 3
- CR-8: the router, `flow-coder` and `CHANGE.md` shall send a visual change to `design` first. Replaces: row 2
- CR-9: a closed `poc` with screens shall name the design step as what comes next, and `add` shall refuse to grow it; `list` shall flag a closed plan that never said whether it has screens. Replaces: new, asked for by the user during the build

### Where values come from
| Value | Source at run time | Default |
|---|---|---|
| Page budget and findings | `glance.toon`, written by `glance.py` | none, required |
| Score bars | one table in `verify_design.py`, taken from design core step 8 | glance and fit 8, the rest 7 |
| Accepted findings | `waivers.csv`, id and reason | none |

## 4. What must not change
- KEEP-1: a plan without screens closes with the same steps as before, plus one word at `init`
- KEEP-2: `--no-tests` still closes a plan whose tests can't run
- KEEP-3: `system.py` and `glance.py` give the same results as before

## 5. Who and what it touches
| Touched | Effect | What has to happen |
|---|---|---|
| Existing data | plans opened before have no screens value | `close` names the command that sets it |
| Other callers, APIs, exports | `goalcup` and `persist` call `close` | none, same exit codes |
| Roles and permissions | none | none |
| Screens and translations | none | none |
| Docs and training | plans, design, flow-coder, th3-skills | updated in this change |
| Running cost | none | none |

## 6. Release and undo
- **Release:** all at once, with the next minor version
- **Undo:** revert the commit; plans keep an unused `screens` value

## 7. Done means
The billing app as it closed is refused, and closes after its UI is reworked through the design skill.

## 8. Left out
- A hook that blocks edits to style files: it would also fire outside plans.
- Proof that a person made the pick. The file can say `user`; the script can't know.

## 9. Assumptions
- A `poc` keeps its throwaway screens without a design check, and the report says so.
- Only main session, no subagents: the council's five lenses were gone through inline. Contrarian: an agent would pick `none` to skip the check, so CR-6. Outsider: "same" was needed for work that only uses screens. Executor: file times, as the qa check already does.
