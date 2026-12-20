---
name: qa-test-design
description: >-
  Business-first test case design: onboard on how the business works, one feature at a time (actors,
  documents, states, decision points, who owns each rule) from the project's knowledge vault, wiki,
  source and tickets; confirm that map with the owner and file it as one vault note per feature;
  then design cases with a condition table, a decision table and a state transition model (main,
  alternative and invalid moves), each with example data and an observable Expected; then find the
  gaps: what no case covers, and which part of the design let each past defect through
  (coverage.py). Use WHENEVER the work is "design test cases", "test scenarios for feature X",
  "decision table", "state transition", "business QA", "onboard me on the business", "what did our
  test cases miss", "root cause of escaped bugs", "data-testid", "selectors for automation", "prepare the screen for automated tests", "gap analysis", "ออกแบบเทสเคส", "ทำ decision table",
  "หา gap ของเทสเคส", "ทำไมบัคนี้หลุด", or before writing cases for a new or changed requirement.
---

# Test design: business first, then cases, then gaps

**In** a feature (or a ticket) and the project's knowledge · **Out** a business map note per feature
in the vault, `<run>/<feature>.toon` (model + cases), `gaps.md`, and the cases ready for evidence
(`qa/evidence`).

```bash
S=skills/shipped/software-engineer/qa/test-design/scripts
uv run --script $S/coverage.py <run>/<feature>.toon --out <run>/gaps.md     # exit 0 only with no gap
uv run --script $S/coverage.py --selftest
```

## 1 · Onboard: learn the business, one feature at a time

Design from business logic, not from the screen. Before a single case:

1. **Read what the project already knows.** The knowledge vault first
   ([agent-kit rag](../../../agent-kit/rag/SKILL.md): `vault.py query "<feature>"`), then the wiki,
   the domain notes, the route and permission config, past test notes and defects. Retrieval is a
   pointer: open the note before relying on it.
2. **Write the feature's business map**, in this order: who acts (each role and what it may do) →
   the documents or records it produces → the states a record goes through → the decision points
   and the values each condition can take → who decides each rule (our team, the customer, the
   regulator). Walk the whole business flow end to end, including the steps before the feature
   (checkout needs a check-in first; a cancel needs a submitted document).
3. **Ask once, all at once.** Collect every ambiguity into one message for the owner (the gates in
   [`references/techniques.md`](references/techniques.md)), and record each in the model's
   `questions` table. A rule only the BA, PM or PO can answer goes to them; a contradiction in the
   sources, or a question a whole feature hangs on, is `blocker`. Owner out of reach: keep designing
   around the question, write the assumption into the case's Expected ("assumes N=30 days"), and
   leave it open. Still unanswered when testing starts → a bug or a blocker, never a guess.
4. **Confirm, then file.** Show the map to the owner. Once confirmed, file it as one note per feature:
   `vault.py note --type concept --title "Feature: <name>" --body …` (or the project's own feature
   folder when the vault is hand-built). Only the main session writes the vault; re-index after.
   The vault is local: no credentials, keys or customer data go into a note, and none are copied out
   of one into a run.

Clear about 90% of the feature before designing; hold what is unclear, and raise questions early
when they block another feature.

## 2 · Design: condition table → decision table → state transition

One `<feature>.toon` per feature carries the model and the cases (format in `coverage.py --help`).

| Technique | Use it for | Gives |
|---|---|---|
| Condition table | the rules as stated (rates, limits, who may act) | `conditions` with every value a condition can take |
| Decision table | conditions that combine into an outcome | `rules`: every meaningful combination → its outcome (R1), mapped to main (R2) or alternative (R3) flow |
| State transition | a record that moves through states | `states` + `transitions` R2 main · R3 alternative · R4 valid · R5 invalid; every R5 is a negative case |
| BVA / EP | numeric limits, value families | one case at each edge, one per class, not every value |
| Change requirement | a rule that changed | a new flow version, drawn in a new colour, and the cases it breaks |

Every case has an id (`TS_nnn`, scenario `TSI-nnn`), what it covers (TR ids and/or a rule id),
**example data**, and an **Expected that is observable**: the text on screen, the status, the row,
the value in the response. That Expected is what `qa/evidence` later checks the run against.
Full rules, ID scheme, gates and deliverables: [`references/techniques.md`](references/techniques.md).

**Cases that will be automated** name their elements by the id in `design/elements.toon`, which design writes with
the screen, so the test can be written before the code is finished. The rules and the check:
[`references/testable-elements.md`](references/testable-elements.md).

## 3 · Gaps and root cause

Add the existing test cases and the defect history (tickets, QA notes, failed runs) to the model:
each defect's `hit` names the model ids it went through. **Classify before you fix**: run
`coverage.py` with the defect's `hit` against the first map, write the result into `was`
(business or design) and the map note, then extend the model. After the fix the defect moves to the
Defect trace with the cases that now cover it, and `was` keeps the root cause. Then run `coverage.py`:

| Section | Means | Fix |
|---|---|---|
| Business model | a state with no way in or out, two transitions on the same event and guard, no invalid move at all | the map is wrong or incomplete: back to step 1 |
| Not covered | a transition, a decision rule or a condition value no case reaches | add the case |
| Cases | a case that covers nothing, cites an unknown id, or lacks data or Expected | fix the case |
| Defects | **business gap**: the defect went through something not in the model · **design gap**: it was in the model, no case covered it | the root cause; add the missing piece, then the case |
| Open questions | asked, not answered; blockers first | chase the owner; at test time it is a bug or blocker |

Exit 0: no gap and no open question. 2: the design is clean, questions are still open. 1: gaps.

Hand over `gaps.md` with the root cause per defect in one line each, then the new cases.

## Rules

- **Business before screens.** A case written from the UI alone tests what was built, not what was
  needed.
- **Read-only on the source.** Onboarding reads tickets, notes and code; it changes nothing there.
- **Mock data in examples** follows [thai-mock-naming](../../../global-rules/thai-mock-naming/SKILL.md)
  (ทดสอบ / นามสมมุติ), never a real-looking name.
- Outputs: `<feature>.toon` + `gaps.md`; a draw.io state diagram and an `.xlsx` (State Register,
  Transition Table, Test Scenarios, Legend & Q&A) when the owner asks for them.
