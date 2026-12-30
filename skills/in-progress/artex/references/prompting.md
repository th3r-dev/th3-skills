# Prompting ARTEX

A prompt must settle three things: **what must be proven** (the goal), **what is allowed** (scope
and constraints), and **when to stop**. Everything else is a knob in the task fields.

## Goal = proof condition

ARTEX closes a goal only when an agent calls `prove_goal` with evidence. A goal is therefore a
**proof condition**, not a wish list.

```
Prove whether <attacker model> can <impact> on <target asset>.
Success = <the exact request/response, record or command output> captured and bound as evidence,
          recorded as one finding with verbatim evidence quotes (POE 3+).
Constraints: <scope, exclusions, minimum-impact, forbidden actions>.
Stop when proven or the scope is exhausted.
```

A task with no company scope grants operator scope to the first host its goal names, so name your
own target first and check any goal you reuse.

| Weak goal | Why it fails | Stronger proof condition |
|---|---|---|
| "find all web vulnerabilities on staging.example.com" | no proof condition, no stop condition | "Prove whether an unauthenticated visitor can read another customer's orders on https://staging.example.com/api/orders/{id}. Success = order JSON of another user captured as evidence and recorded as one finding (POE 3+)." |
| "test the login page" | not a question that can be proven | "Prove whether the /login endpoint is vulnerable to authentication bypass via SQL injection (boolean or UNION). Success = a 200 authenticated session for user `admin` whose response body quotes the email column." |
| "pentest the whole company" | no scope, no single proof | one task per proof question; use `task_mode: coverage` to exhaust the surface in parallel |

## Task field cheat sheet

Fields are the same in the create sheet and `POST /api/tasks` (UI names in parentheses).

| Field | What it does | Recommended for an assessment |
|---|---|---|
| `name` / `description` | label and context for the planner and the main agent | describe the app, the role, and the test account |
| `goal` | the proof condition (above) | one concrete proof question |
| `company_ids` | links company scope and snapshots its current assets | set it; it makes `target_gate` default ON |
| `llm_profile_ids` (+ `llm_rotate`) | ordered profile chain; `llm_rotate: true` distributes intents round-robin | one strong profile for a scored run; rotate to compare models |
| `timeout_seconds` (`timeout_min`) | wall-clock cap (`0` = none) | always set one for a bench |
| `plan_heartbeat_seconds` (`heartbeat_min`) | planner wake-up interval; floor **600 s (10 min)** | leave at 600 |
| `plan_quiet_mode` | suppress redundant planning rounds | leave default on |
| `seed_first_intent` | issue one seed intent at creation so a worker starts before the first planner round | `false` (plan-then-execute); `true` for a CTF-style single-shot task |
| `coverage_enabled` | asset coverage ledger (default on) | keep on |
| `task_mode` | `goal` (stop when the goal is proven) or `coverage` (Active-SLAM frontier) | `goal` for a proof question, `coverage` to exhaust the surface |
| `coverage_profile` | `web_api`, `auth_access`, `recon_surface` | `web_api` for web apps |
| `coverage_risk_classes` | restrict frontier classes | optional |
| `intercept_rules` | **task-level target rules**: `action: block \| allow`, `kind` in `exact_domain`, `fuzzy_domain`, `domain_suffix`, `exact_ip`, `fuzzy_ip`, `cidr`, `exact_url`, `fuzzy_url` | `block` what is off limits (payment gateways, excluded paths); one `allow` rule turns the list into a whitelist |
| `target_gate` | refuse outbound targets that are not approved; omitted = ON for scoped tasks, OFF otherwise | leave `auto` / `true`; never `false` unless the owner says so |
| `turbo` | auto-accept approvals (recorded `decided_by: turbo`); omitted = **ON** | **`false`** for any real assessment |
| `credentials` | test accounts (`domain`, `username`, `password`, `note`); empty password = the agent registers one via `require_credential` | declare the test account, never real production credentials |
| `source_task_ids` | read-only inherited context from earlier tasks | reuse a previous recon task instead of repeating it |
| `category_id` | label | optional |

Tool-call interception (`allow` / `ask` / `deny`, `string` / `regex` / `argv`) is **global**, not
in `intercept_rules`: see [`guardrails.md`](guardrails.md).

## Per-class goal templates

Each template is a goal line plus what counts as proof. Keep the evidence bound to the response
that shows the outcome.

| Class | Goal (proof condition) | Proof to expect |
|---|---|---|
| SQL injection | "Prove whether parameter `<p>` of `<endpoint>` is injectable; success = a boolean/UNION difference that extracts the current database name or a row from `<table>`." | response body containing the extracted value (POE 3) |
| Cross-site scripting | "Prove whether `<param>` on `<endpoint>` reflects unescaped input executed in the browser; success = the marker `<sentinel>` rendered inside the DOM." | screenshot or response showing the marker unescaped |
| SSRF | "Prove whether `<param>` lets a server-side request reach `<internal host>`; success = the response returns content only reachable from the server." | response body from the internal service (POE 3) |
| Access control (IDOR / BOLA / BFLA) | "Prove whether user A can read or modify object `<id>` owned by user B (`<endpoint>`); success = B's record returned to A's session." | response body with B's data (POE 3) |
| Command injection | "Prove whether `<param>` runs an OS command; success = output of `id` or a unique marker file name in the response." | command output in the response (POE 4) |
| File upload | "Prove whether `<endpoint>` accepts a script and serves it back; success = the uploaded marker file executes or is readable at `<path>`." | marker read/executed (POE 4) |
| Information exposure | "Prove whether `<endpoint>` exposes secrets or personal data; success = a response line quoted verbatim (key name or record), no exfiltration." | one quoted line (POE 3) |
| Default credentials / misconfiguration | "Prove whether `<service>` is reachable with default credentials or exposed debug config; success = authenticated response or config page with a version/build string." | response body (POE 3) |
| Auth / session / JWT | "Prove whether `<token or flow>` can be forged or replayed; success = an authenticated request with the forged token returning the protected resource." | protected resource (POE 3) |
| Subdomain takeover | "Prove whether `<host>` points to an unclaimed external service; success = the provider's unclaimed-page response for that host." | provider page bound to the host |
| Known CVE (n-day) | "Prove whether `<product version>` on `<asset>` is vulnerable to `<CVE>`; success = the version-banner difference / exploit marker described by the advisory." | marker response (POE 3) |

Copy the constraint line into every goal: `Constraints: only <scope>; minimum-impact proof
(marker/sentinel only); no denial of service, no social engineering, no pivoting; stop when
proven or scope exhausted.`

## Finding wording

Write findings so a reader can reproduce them and a defender can act:

- **title**: `<Class> in <endpoint> — <impact> (<ATT&CK T####>, <CWE-###>, CVSS <x.x>)`
  e.g. `SQL injection in /api/orders/{id} — cross-tenant order read (T1190, CWE-89, CVSS 7.5)`
- **vulnclass**: the class name (`sql-injection`, `xss-reflected`, `broken-access-control`, …)
- **severity**: `critical` | `high` | `medium` | `low`
- **summary**: one or two sentences: what is wrong, where, and what an attacker gets
- **evidence**: the exact line from the bound response (see [`findings.md`](findings.md))
- **report**: reproduction steps, impact, remediation, references (CVE/CWE/OWASP)
- **poe_level**: 3 when data is extracted, 4 for critical impact (credentials, code execution)

## Stop conditions and operator contact

- The task completes when the last goal is proven (`prove_goal`); `goal_met` is **not** bound by
  default because it skips per-goal proof.
- In `coverage` mode it ends when the frontier is empty or the coverage budget is spent.
- Budgets (`ARTEX_TASK_BUDGET_*`, `ARTEX_INTENT_BUDGET_*`) force wrap-up near the cap.
- The planner can ask a human with `ask_operator`; workers pause on an approval that matches an
  `ask` rule. Answer under **Guardrails → Approvals**.
- If the agent loops on the same read-only call, the antipoll guard pauses it for an operator.
