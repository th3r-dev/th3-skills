# Techniques: rule codes, IDs, gates, deliverables

## Rule codes (stamp every row with one)

| Code | Means |
|---|---|
| R1 | decision-table combination: each meaningful mix of condition values |
| R2 | main flow: the happy path through the states |
| R3 | alternative flow: valid but not the usual route |
| R4 | valid transition: any legal move (R2 or R3) |
| R5 | invalid transition: an illegal move the system must block; always a negative case |

## IDs (auto-increment, never skipped, never reused inside one feature file)

| ID | Shape |
|---|---|
| State | `ST-01`…`ST-99` |
| Transition | `TR-01`…`TR-99` |
| Condition | `C1`, `C2`… |
| Decision rule | `DT-01`… |
| Test scenario | `TSI-001`…`TSI-999` |
| Test case | `TS_001`…`TS_999` |

ST, TR, C and DT ids are scoped to the feature file. TS_, TSI and question ids are unique across
the whole design, so a defect or a question that spans two features is listed in each file with that
file's ids.

Every TR has one From and one To state. A scenario (TSI) is one path; each case (TS_) belongs to one
TSI and may cover several ids on that path (`TR-01;DT-01`). Two transitions never share From + Event +
Guard + To; the same event and guard leading to a different state is a decision, not a duplicate.
When an actor decides who may move a record, list `actors` and name the actor on each transition, so
"staff may, owner must" rules are checked instead of living in a guard's free text.

## Clarification gates (ask before designing; all in one message)

| Gate | Fires when | Ask |
|---|---|---|
| AC1 | a decision point is ambiguous | "What decides between X and Y?" |
| AC2 | a condition's values are unclear | "Which values can C take, and what are the edges?" |
| AC3 | a combination looks impossible | "Can C1=yes and C2=no happen? If not, why?" (kept in `rules` with outcome `impossible`: greyed, needs no case) |
| AC4 | a state has no clear entry or exit | "How does a record reach / leave this state?" |
| AC5 | a loop is possible | "Is looping allowed? Bounded or single-cycle?" |
| AC6 | a terminal state's behaviour is unclear | "After this state, can anyone act on the record?" |
| AC7 | the rule's owner is unclear | "Who decides this: our team, the customer or the regulator?" |
| AC8 | the sources contradict each other | "The notes say X and also Y; which holds?" (status `blocker`: nothing downstream is designed as settled) |

## State types

`initial` (exactly one) · `active` · `decision` · `terminal` · `terminal*` (terminal with an
escape, such as retry). Self-loops are transitions too: list them.

## Steps for a state model

1. States: id, a noun-phrase name, entry and exit trigger, type.
2. Transitions: From → To, the event, the guard, the action or output, the rule code. List every R5.
3. Completeness: every state has a way in (except initial) and a way out (except terminal);
   no orphans. Fire the gates for any gap.
4. Scenarios: one per transition, valid and invalid, each with its pre-condition and example data.

## Deliverables on request

- draw.io state diagram (drawio skill): rounded boxes for states, a filled circle for initial, a
  double border for terminal; arrows labelled `[TR-nn] Event [Guard] / Action`; R2 solid blue, R3
  solid green, R5 dashed red; a legend.
- `.xlsx`, four sheets: State Register · Transition Table (colour by rule, row 1 frozen) · Test
  Scenarios · Legend & Q&A (every gate's answer).
- Summary counts: states, valid transitions (R2+R3+R4), invalid (R5), scenarios, cases.

## Change requirement

Version the flow: the new version in a new colour beside the old one (v1 blue, v2 another colour),
then mark the cases the change breaks and the ones it adds. A business swimlane next to the flow
shows which actor each changed step belongs to.
