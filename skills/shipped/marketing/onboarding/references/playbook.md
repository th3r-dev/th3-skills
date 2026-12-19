# Onboarding playbook

Adapted from Corey Haines' [marketingskills `onboarding`](https://github.com/coreyhaines31/marketingskills/tree/main/skills/onboarding)
(MIT). Numbers from practitioner sources are rules of thumb; check them against the product's own data.

## Shortest path to value

The fewest steps to enough value that the user can decide "this is for me". It is not the fastest
route to any value, and it is not a feature tour. Every step is another decision, and decision time
grows with the number of choices (Hick's Law), so each extra step means more people drop off.

- 40 to 60 percent of free-trial users leave after one session; 75 to 80 percent of trial
  abandonment happens on day one.
- Three passes: inventory every step (teams undercount theirs by about half), remove what isn't
  needed for first value (configuration, profile completeness and advanced settings almost never
  are), rebuild in value-first order, then measure and cut again.
- Patterns: Stripe gets to a real charge in a few lines of code; Calendly gets to a shareable
  booking link in three steps; Notion starts nearly empty and reveals features as they are needed.

## Activation models

| Model | Fits when | Watch |
|---|---|---|
| Freemium | the free tier delivers value and hits limits that motivate upgrading | give away too much and nobody pays (Evernote); hook, then limit (Notion) |
| Free trial (3, 7, 14, 30 days) | shorter trials force fast value, longer ones suit long setup | card-required trials convert more trial to paid on fewer signups: compare visitor to paid, not trial to paid |
| Paid trial | a small fee filters tire-kickers | collects payment details up front |
| Money-back | value arrives inside the refund window | full price up front |
| Consultation | high price, complex setup, a human gets the user to value | doesn't scale cheaply |

The market picks the model (Brian Balfour, Model-Market Fit): price, buyer, sales complexity, time
to value and competitor norms decide what will work.

## Finding the activation event

1. Signup is time zero. Choose an early window (first 7 days) and a later retention outcome (back
   in week 4) that fit the product's cadence.
2. Include every eligible signup with full follow-up. Show recent cohorts apart; don't count them as
   churned, and don't restrict the denominator to people who already activated.
3. Compare actions inside the early window only. Behavior in the retention window can't also be
   the predictor.
4. Treat strongly correlated actions and frequency thresholds as hypotheses; report counts,
   uncertainty and segments; confirm on a later mature cohort.
5. Test whether pushing users toward the action improves retention. Correlation is not cause.

Examples: project tool, create a first project and add a teammate; analytics, install tracking and
see a first report; design tool, create and export or share a first design; marketplace, complete a
first transaction; game, finish the first loop (play, reward, choose what's next).

## Why the mechanics work

- Endowed progress: people persist more when progress looks started for the same remaining work
  (car-wash loyalty cards, 34 vs 19 percent redeemed). A head start in a checklist is a hypothesis to
  test, not a proven uplift.
- Peak-end: an experience is remembered by its high point and its end. Give the first session a clear
  win and end it on one.
- Motivation, ability, prompt (BJ Fogg): an action happens when all three meet. If a step isn't
  happening, one is missing.
- Boosters and blockers (Ramli John): add pre-filled data, templates and quick wins; remove required
  fields, dead ends and confusing empty states.

## Experiments worth running

Change one thing at a time and judge by activation rate, time to activation and later retention,
never by tour or checklist completion alone.

| Area | Tests |
|---|---|
| Friction | email verification during vs after onboarding, example data vs empty state, templates, OAuth sign-in, fewer required steps or fields, skip options |
| Order | value-first order, hard steps moved later, one path vs a path per role |
| Progress | progress bar, 3 to 5 vs 5 to 7 checklist items, a head start with the same remaining work, a celebration on completion |
| Guidance | one in-context prompt vs a short optional tour, tooltip vs modal |
| Personalization | a one-question welcome form (role or goal) that changes the first screen |
| Pull-back | incomplete-setup email timing, a "pick up where you left off" screen, a personal message for high-value accounts |
