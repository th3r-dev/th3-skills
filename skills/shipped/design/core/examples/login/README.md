# Login from a one-line prompt

The `login` case of [`benchmarks/thin-prompts.toon`](../../benchmarks/thin-prompts.toon): "create a
login page /th3-skills:design", nothing else. [`../../benchmarks/login/default.html`](../../benchmarks/login/default.html)
is the template that request used to produce; `index.html` is what the
[short-prompt path](../../SKILL.md#build-from-a-short-prompt) made from it.

**Assumed facts** (the prompt had none; from `seed.py visual`: verb *borrow*, black and white with one
accent, one detail close): Presta, a neighbourhood tool library. Members sign in to borrow tools.

**References** (Inspo `recommend` + `search_screens`, page type auth; saved to the gitignored
`benchmarks/login/out/refs/`, not committed because they are other sites' screenshots):

| Ref | Take | Leave |
|---|---|---|
| R01 cooperhewitt.org sign-up | condensed heavy caps wordmark, a hard rule over the form | the photo, the orange label block |
| R02 dropout.tv sign-up | yellow on black kept for the one action | the photo hero |
| R03 curiositystream.com sign-up | the real catalogue beside the sign-in | the dark overlay |
| R04 fontshare.com | hairline-ruled rows with the status at the right | the cream ground |
| R05 gitbutler.com | the real product at true size | the serif display |

Inspo's auth captures are mostly the landing page behind the sign-up URL, so the refs give parts,
not a login layout.

Round 5 added real login screens captured in the browser at 1280 and 390: Stripe, Linear, Vercel,
Figma, Mailchimp, Are.na, GitHub. Taken: one quiet centred column, no hero panel; the reset link on
the Password label's row (Stripe, GitHub); one brand element at the page edge (Stripe's ribbon).

**Defaults left:** centered glass card on a purple gradient, "Welcome back", social-button row,
purple primary. In their place, round 5: a tool rail across the top edge, the
library's pegboard, with each tool on its hook; a tool out on loan is its dashed amber outline. Amber
fills only the Sign in button. Round 4 (a shelf list beside the form) and rounds 1–3 (a loan tag,
then a shadow board, no references) are in the benchmark log.

**States:** default; error on the field it belongs to (`aria-invalid` plus a message); busy (button
disabled, "Signing in…"). Password show/hide is a 44 px button with its own name.

Re-bench from `core/`:

```bash
uv run --script scripts/glance.py --out benchmarks/login/out benchmarks/login/default.html examples/login/index.html
```

Icons: [Font Awesome Free](https://fontawesome.com) 6.7.2 (hammer, screwdriver-wrench, paint-roller, ruler-combined, trowel, plug, broom, toolbox, eye), CC BY 4.0.
