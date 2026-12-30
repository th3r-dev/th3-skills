# Red-team wording

The offensive vocabulary and how each idea maps onto an ARTEX field. Use it in goals, finding
titles, reports and retest notes.

## Rules of engagement

| Term | Meaning | Where it lives in ARTEX |
|---|---|---|
| **Engagement / assessment** | one contracted piece of work | one **task** (or one per proof question) |
| **Rules of Engagement (RoE)** | allowed actions, window, noise, escalation contractor | goal `Constraints:` line; `intercept_rules`; approval rules |
| **Scope / out-of-scope** | assets in and explicitly out | company `company_scope`, task `task_scope`, `target_gate`, asset interception `block` rules |
| **Authorization / letter of authorization** | written permission | the scope file (owner + authorization), never a prompt line |
| **Threat model / adversary emulation** | testing against a realistic actor | goal wording ("an unauthenticated visitor…", "a low-privileged user…") |
| **TTPs** | Tactics, Techniques, Procedures | ATT&CK IDs in finding titles |

## Kill chain and ATT&CK

**Lockheed kill chain:** reconnaissance → weaponization → delivery → exploitation → installation
→ command and control → actions on objectives. **Initial access** is the first foothold;
**privilege escalation** is vertical (admin) or horizontal (another user); **lateral movement** is
pivoting across hosts; **persistence** survives restart; **defense evasion** hides activity;
**credential access** gets secrets; **collection / exfiltration** moves data; **impact** is the
damage (ransomware, wiper, DoS).

**MITRE ATT&CK:** tactic (the "why" — Initial Access, Execution, Persistence, Privilege
Escalation, Defense Evasion, Credential Access, Discovery, Lateral Movement, Collection, Command
and Control, Exfiltration, Impact), technique (`T1059`), sub-technique (`T1059.001`), procedure
(how a specific actor does it). Put the technique in the finding title:

`SQL injection in /api/orders/{id} — cross-tenant order read (T1190, CWE-89, CVSS 7.5)`

## Vulnerability wording

- **Vulnerability** (the weakness) ≠ **exploit** (the action/code) ≠ **payload** (what runs) ≠
  **PoC** (minimal proof).
- Identifiers: **CVE** (id), **CVSS** (base/temporal/environmental score + vector), **CWE**
  (weakness class), **EPSS** (exploit likelihood), **KEV** (known exploited in the wild).
- **Zero-day** (unknown to the vendor) vs **n-day** (patched, target unpatched).
- Class names: SQL injection (`sql-injection`), XSS stored/reflected/DOM (`xss-stored`,
  `xss-reflected`), SSRF, XXE, OS command injection (`command-injection`), path traversal / LFI /
  RFI, insecure deserialization, CSRF, open redirect, IDOR / BOLA / BFLA
  (`broken-access-control`), authentication bypass, session fixation, JWT `alg=none` / key
  confusion, race condition, business-logic flaw, security misconfiguration, secrets exposure,
  subdomain takeover, dependency / supply-chain, request smuggling.
- **Exploit chain** — chaining low findings into real impact. **Proof of exploitation (PoE)** —
  evidence the exploit works; ARTEX's `poe_level` 0–4 ([`findings.md`](findings.md)).
- **Retest**: still reproducible / fixed / cannot confirm (`reproduced` / `fixed` /
  `inconclusive`).

## Wording templates

**Goal (proof condition):**

> Prove whether a low-privileged user can read another tenant's records on `<asset>`.
> Success = the record returned to the wrong session, captured as one finding with the exact
> response line quoted (`POE 3+`). Constraints: only `<scope>`; minimum-impact proof; no DoS, no
> social engineering, no pivoting; stop when proven or scope exhausted.

**Finding:**

> **High · SQL injection · `https://app.example/api/orders/42` · T1190 · CWE-89 · CVSS 7.5**
> `id` parameter is injectable with boolean/UNION. A low-privileged user read tenant B's order
> (`poe_level: 3`). Evidence: bound request/response; quote: `<exact line>`.
> Fix: parameterised queries; server-side authorisation on the tenant id.

**Retest note:** "Re-ran the bound request on `<date>` after the fix; response is now 403, the
former quote no longer appears → verdict `fixed`."

## Mapped to ARTEX fields

| Red-team idea | ARTEX field / tool |
|---|---|
| Scope & authorization | company `company_scope`; task `task_scope`; `target_gate`; asset `block` rules |
| Recon / enumeration | asset graph (`root_domain → subdomain → ip → service → app → endpoint`); `insert_assets`, `list_assets`, `record_fact` |
| Attack chain | planner's **todolist**; each step an **intent**; exploration graph `goal → intent → fact → finding`; **anchors** link to assets |
| Exploitation proof | finding `severity`, `vulnclass`, `summary`, `evidence`, `report`, `poe_level` 0–4, `verification_status`, `traffic_bindings` |
| Impact / retest | `status` (`confirmed`, `fixed`, `false_positive`, `risk_accepted`…), retest verdicts, `report_state` |
| ATT&CK in report | finding title with `T####`; `cwe` field; CVSS in the report body |
| Credentials / opsec | task `credentials`; `require_credential` / `save_task_credential`; budgets; noise profile |
| Stop / cleanup | `prove_goal`; `kill_work`; `steer_work`; task pause; intent cancel |

## Safety gate

Aim this only at systems the team owns with written sign-off, or the local practice labs in
[`practice-targets.md`](../../../shipped/security-team/references/practice-targets.md). A public
host that is not yours is a third-party target: stop, say so, offer a lab or a signed-scope
target instead.
