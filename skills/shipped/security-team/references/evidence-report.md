# Internal finding report: one confirmed finding to a fix ticket

Comes after the scope file (system owner sign-off, e.g.
`../harness/vdh/scopes/own-system.example.json`) and [`cloudflare-audit.md`](cloudflare-audit.md)
(finding and disproving). This file is what to do once exactly one finding survives: capture
proof, rate the fix priority, write the ticket, hand it to the fixers, then close the loop.

The failure this prevents: a real finding with weak evidence cannot be reproduced by the
engineer and sits in the backlog, and a weak finding with strong language burns a sprint on
nothing. Both are self-inflicted.

## 1. Gate: is it a finding at all?

The asset must be in the scope file with a named system owner sign-off (staging such as
`https://staging.example.test`, or a deliberately vulnerable lab). Not in the file: stop.

A candidate that is "missing best practice", a version banner, a TLS/cookie-header nit, or a
known-vulnerable library without a working PoC is a backlog hardening note, not a finding.
Label it that way instead of raising a ticket at P1-P3.

### Classes that look like findings and are not

| Class | Why it is not a finding | What would make it one |
|---|---|---|
| Google Maps / Maps JavaScript API key in page source | Not inherently sensitive; the key only spends billable quota, and a usage cap can be set. | Never, for a Maps key alone. A key that reaches non-public data is a different finding. |
| Other public-by-design client keys (analytics, client-side OAuth id, public map/render keys) | The value is meant to ship to browsers. | Only if the key grants a privileged action or private data. |
| Version / banner / stack disclosure | Hardening note. | A working exploit that uses the version. |
| Missing headers, TLS config, cookie flags on non-sensitive cookies | Hardening note. | A demonstrated attack that the missing control enables. |
| Open redirect on an unauthenticated page | Low value alone. | Redirect into a token-leaking flow. |

The rule: **a credential is only a finding when it grants access to something that should not be
public.** Proof of validity is not proof of impact. If the impact is quota or billing only, rate it P4-P5.

## 2. Capture proof before writing prose

Prose decisions are cheap to redo; evidence is not. Capture first, in this order:

| Evidence | How | Why it is required |
|---|---|---|
| Raw request | verbatim method, path, headers, body | the engineer reproduces from this, not from your description |
| Raw response | status, headers, body excerpt | the claim is the response, not your reading of it |
| Baseline / control | the same request in a form that should fail or that uses a known-invalid value | separates "the server accepts this" from "the server accepts everything" |
| Reproduce twice | clean session, second run | one-shot findings are dismissed |
| Redactions | personal data, tokens, internal ids | never ship live PII to make a point |

Rules that keep evidence honest:

- **A status code is not proof.** `200` on `/.git/config` means nothing until you compare it
  to `200` on a path that cannot exist. If the two bodies are byte-identical, it is a
  catch-all and there is no finding.
- **A "valid key" needs one call that should fail if it were restricted.** For example, a
  cloud API key used from a non-browser client (no `Referer`, no origin) returns data when
  unrestricted and an explicit denial when the restriction is enforced. Report the
  distinction, not just "the key exists".
- **Test the negative control.** Denial responses are evidence too. If the same test against
  a second, correctly-configured instance denies, say so: it proves the first result is not
  ambient behaviour.
- **Prove the primitive, not the theory.** An open redirect needs a canary domain that
  actually lands; a redirect parameter that strips external values is not a finding, and the
  sanitizer is worth recording as a non-finding.

## 3. Rate the fix priority honestly

Use CVSS or **P1 Critical, P2 High, P3 Medium, P4 Low, P5 Informational**. It sets the order of the fix queue, nothing else.

- Pick the priority the impact supports, not the one that gets it fixed faster.
- State the ceiling in the report. "Billing/quota abuse, no non-public data" is Low; "attacker owns the platform" without proof makes the ticket get argued instead of fixed.
- Note if the same issue is already open in the tracker; link it instead of filing again.
- Do not bundle. One finding per ticket; a second issue is a second ticket.

## 4. Write the fix ticket

Keep one field each, in this order:

**Title** - `<what is exposed> in <where>` plus the impact in parentheses.
`Exposed, unrestricted API key in page source on staging.example.test (billing abuse)`. Not "API key
found" and not "Critical RCE" when it is not.

**Affected asset** - host, path, component and version, exactly as in the scope file.

**Steps to reproduce** - one action per step, starting from a clean session; every step a URL,
control name or exact value; 3 to 7 steps; the last step is the observation that shows the impact.
Raw request/response and the negative control from §2 attach here.

**Impact** - what an attacker gets, in plain past tense for what you did. Nothing the evidence does not carry. Priority from §3.

**Fix recommendation** - the change that closes it (code, config, rule), and what not to do (blocklist the payload).

**Retest steps** - the exact request that must now fail and the control that must still work.

## 5. Make the prose readable (run the humanizer)

Prose that reads like a chatbot gets skimmed by the engineer picking up the ticket. If the `humanizer` skill is
available (`~/.claude/skills/humanizer` in this setup, or the equivalent), run the report
through it. The tells that matter most in security write-ups:

- **No em dashes in prose.** Replace with a period, comma, or parentheses. Also no ` -- `.
- **No decorative bold labels.** `**Impact:**` is fine as a heading; bolding mid-sentence to
  add emphasis is a tell. Use plain words.
- **Watchlist words out:** actually, crucial, additionally, in other words, for contrast,
  the key point, showcase, robust, seamless.
- **No arguing with an absent reader.** Drop "it is important to note" and "this is not X but
  Y" constructions that answer nothing.
- **Straight quotes and ASCII** unless the writer's own style uses otherwise.

Keep code, commands, paths, URLs, and CVSS strings byte-exact. Never "humanize" a payload or
a repro command.

## 6. Draw the attack path

One diagram beats a paragraph of impact prose. Use `diagram-design`: a left-to-right chain
of 4–5 nodes (where the secret/entry lives → what the attacker does → what it reaches →
who pays), with the vulnerable node as the single accent, plus one annotation box for the
proof and one for the honest limit. Export PNG at 2× and embed it as a captioned figure in
the report.

## 7. Build the document

Use `documentation/doc-style` so the report matches the house style instead of a one-off
layout: one Markdown source, front matter with `title`/`subtitle`/`author`/`date`/`version`, then
`build_doc.py` to PDF (add `--formats pdf,docx` when the reader asked for Word). Set `author` to the person filing so the report is attributable.

## 8. Handoff

1. **Fix**: the ticket goes to [software-engineer](../../software-engineer/SKILL.md). The fix PR links the ticket.
2. **Retest**: after the fix lands on staging, rerun the retest steps and attach the evidence through
   [qa ticket-report](../../software-engineer/qa/ticket-report/SKILL.md): request/response before and after, plus the control.
3. **After the fix** (a finding is not closed without these):
   - a regression test that fails on the old behaviour, added in the fix PR;
   - where possible a detection rule (log query or WAF/alert rule) that matches the attack request, so the same attempt is seen next time.

## 9. Pre-handoff checklist

- [ ] Asset is in the scope file with owner sign-off
- [ ] Not a hardening note (no "missing best practice", no version-only, no TLS)
- [ ] Reproduced twice, second run from a clean session
- [ ] Negative/baseline control captured
- [ ] Priority matches demonstrated impact; ceiling stated
- [ ] Duplicate ticket checked
- [ ] No live PII, no token, no key beyond what proves the point
- [ ] Prose passed the humanizer rules; commands untouched
- [ ] Diagram embedded, figure captioned
- [ ] Fix, retest evidence, regression test and detection rule planned
