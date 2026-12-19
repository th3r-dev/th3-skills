---
name: marketing-onboarding
description: Plan or audit the first run of a product (an app, a SaaS, a web service a client launches, a game's first session) so new users reach the value fast and come back. Names the activation event with its cohort and windows first, then the shortest path to it, a 3 to 7 item checklist, empty states, prompts instead of a tour, the emails that pull people back, and the metrics, saved as a TOON plan that `scripts/onboarding.py check` verifies. Use WHENEVER the user asks "why don't new users stick", "what should the first session do", "onboarding", "activation", "aha moment", "time to value", "first-run experience", "empty state", "onboarding checklist", "product tour", "ผู้ใช้ใหม่ไม่กลับมา", "ออกแบบ onboarding", "ผู้ใช้ใช้ครั้งแรกแล้วหาย", "ทำ checklist ให้ผู้ใช้ใหม่", or wants an onboarding audit.
---

# Onboarding

The first session decides whether a user stays: most free-trial users who leave do it on day one.
Get them to one real result, then let depth come later. Background, models and test ideas:
[references/playbook.md](references/playbook.md).

## Before anything

Read what the project already knows: a strategy note from [`strategy`](../strategy/SKILL.md), the
offer TOON, an existing `onboarding.toon`, analytics exports the user points to. Ask only for what
is still missing:

1. What the product does and for whom (B2B or B2C, self-serve or sales-led).
2. What happens right after signup today, screen by screen.
3. Where people drop off, with numbers if there are any.

## Workflow

1. **Activation event first.** Name the early action that should predict retention ("created a
   first project and invited one teammate"), the activation window (first 7 days), a separate
   retention outcome (back in week 4) and the signup cohort it was read from. Count every eligible
   signup with full follow-up; immature cohorts are shown apart, never counted as churned. Until a
   later mature cohort confirms it, the event is a hypothesis, and the plan says so.
2. **Pick the activation model** (freemium, free trial, paid trial, money-back, consultation) from
   the market, not from preference. It shapes the whole path.
3. **Shortest path to value.** List every step from signup to the activation event (screen, field,
   click, permission, confirmation). Cut, defer, pre-fill or make skippable anything not needed for
   that first result. What survives, in value-first order, is the path.
4. **Checklist, 3 to 7 items**, most valuable first, quick win at the top. Each item ticks when the
   user does a product action, never when they read a slide. Show progress, let them dismiss it.
5. **Empty states, not dead ends.** Each empty screen says what it is for, shows what it looks like
   filled, and has one first action (or example data to start from).
6. **No tour by default.** One dismissible prompt at the point of action, the next prompt after that
   action. A tour only when sessions or support data show a step people can't finish with
   contextual help, kept only if a test shows it raises activation without hurting retention.
7. **Pull them back.** Trigger emails: welcome at once, incomplete setup at 24 h and 72 h, a
   celebration plus next step on activation. One idea per email, each one linking to a specific
   screen. Define "stalled" (X days inactive, setup incomplete) and what happens then.
8. **Metrics.** Activation rate and time to activation by cohort and source, plus the drop-off per
   path step. Change one thing at a time.

The screens themselves (checklist, empty states, prompts) go to [`design`](../../design/SKILL.md);
email copy goes through `humanizer`, and `kien-thai` when it is Thai.

## Output

`onboarding.toon` in the user's work folder (ask for it once), in the layout of
[examples/onboarding/plan.toon](../examples/onboarding/plan.toon), then check it from that folder (the path must stay inside it):

```bash
uv run --no-project python <marketing skill dir>/scripts/onboarding.py check onboarding.toon
```

For an audit, list each issue as finding, impact, recommendation, priority, and point it at the
field of the plan it changes.

## Done when

- `onboarding.py check` passes: activation event with window, retention outcome and cohort;
  evidence is `hypothesis` unless the cohort is mature; 3 to 7 checklist items, each ticked by a
  product action; every empty state has a first action; a tour carries its evidence; metrics
  include activation rate and time to activation.
- Every checklist item, empty state and prompt leads toward the activation event.
