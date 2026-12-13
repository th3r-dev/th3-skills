# Multi-agent vulnerability hunt

Parallel hunters per vulnerability class, independent validator, single
reporter. Based on [Cloudflare's VDH pattern](https://blog.cloudflare.com/build-your-own-vulnerability-harness/)
adapted for Claude Code agents.

## Architecture

```
                    ┌──────────┐
                    │  Lead    │  (this session)
                    │  agent   │
                    └────┬─────┘
                         │ spawns parallel
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
    ┌──────────┐  ┌──────────┐  ┌──────────┐
    │ Hunter:  │  │ Hunter:  │  │ Hunter:  │   ...per vuln class
    │ sqli     │  │ xss      │  │ auth     │
    └────┬─────┘  └────┬─────┘  └────┬─────┘
         │              │              │
         └──────────────┼──────────────┘
                        ▼
                  ┌──────────┐
                  │ Validator│  (different model, cannot file findings)
                  └────┬─────┘
                       ▼
                  ┌──────────┐
                  │ Reporter │
                  └──────────┘
```

## Rules

1. **The finder is never the verifier.** Hunter agents produce candidates.
   A validator agent on a *different model* tries to disprove each one.
   A finding that one agent both produced and confirmed is `needs_validation`.

2. **Disjoint write scopes.** Each hunter writes to its own directory.
   Two agents writing the same path overwrite each other silently.

3. **Budget requests across agents.** Two hunters each doing 1 req/s
   against the same host is 2 req/s. The lead agent sets the total rate
   cap in each brief.

4. **Scope is copied, not inherited.** Every brief carries the full scope
   and forbidden list. A hunter cannot infer scope from the lead's context.

5. **No finding is a valid result.** A hunter that finds nothing writes
   an empty findings file. The finish line checks the file exists, not
   that it has content.

## Vuln classes to hunt (in the scope file)

| Class | Hunter focus | Tool hint |
|-------|-------------|-----------|
| `sqli` | SQL injection in forms, search, API params | `sqlmap`, manual payloads |
| `xss` | Reflected and stored XSS | nuclei xss templates, manual |
| `auth` | Broken access control, IDOR, auth bypass | endpoint enumeration + horizontal priv esc |
| `ssrf` | Server-side request forgery | parameter fuzzing with callback |
| `path-traversal` | LFI/RFI, directory traversal | nuclei lfi templates |
| `api` | API misuse, mass assignment, rate limiting bypass | endpoint discovery + payload testing |

Adjust per scope file. The example scope excludes: DoS, social engineering,
missing headers, TLS issues, clickjacking, version disclosure (hardening notes, not hunts).

## How to run it

### Option A: Parallel Agent calls (simplest)

Send all hunter agents in a single message so they run concurrently.
The lead session (you) stays free to monitor.

```python
# In Claude Code, one message with multiple Agent tool calls:
Agent({
  name: "hunt-sqli",
  model: "sonnet",           # mid tier — bounded tool work
  isolation: "worktree",     # each hunter in its own worktree
  prompt: HUNTER_BRIEF.format(vuln_class="sqli", ...),
})
Agent({
  name: "hunt-xss",
  model: "sonnet",
  isolation: "worktree",
  prompt: HUNTER_BRIEF.format(vuln_class="xss", ...),
})
# ... one per class
```

After all hunters return, spawn the validator:

```python
Agent({
  name: "validate-findings",
  model: "haiku",            # cheapest tier — just re-checking URLs
  prompt: VALIDATOR_BRIEF.format(findings_dir="...", ...),
})
```

### Option B: Workflow script (larger scale)

For 5+ hunters or when you want structured phasing, use a Workflow:

```javascript
export const meta = {
  name: 'vuln-hunt',
  description: 'Parallel vulnerability hunters with independent validation',
  phases: [{ title: 'Hunt' }, { title: 'Validate' }, { title: 'Report' }],
}

const CLASSES = ['sqli', 'xss', 'auth', 'ssrf', 'path-traversal', 'api']
const FINDINGS_SCHEMA = { type: 'object', properties: {
  findings: { type: 'array', items: { type: 'object', properties: {
    title: { type: 'string' }, severity: { type: 'string' },
    evidence: { type: 'string' }, url: { type: 'string' },
  }}}
}}

const results = await pipeline(
  CLASSES,
  cls => agent(hunterBrief(cls), {
    label: `hunt:${cls}`, phase: 'Hunt', model: 'sonnet',
    schema: FINDINGS_SCHEMA,
  }),
  hunt => parallel(hunt.findings.map(f => () =>
    agent(validatorBrief(f), {
      label: `validate:${f.title}`, phase: 'Validate', model: 'haiku',
      schema: { type: 'object', properties: {
        confirmed: { type: 'boolean' }, reason: { type: 'string' },
      }},
    }).then(v => ({...f, verdict: v}))
  ))
)

const confirmed = results.flat().filter(Boolean).filter(f => f.verdict?.confirmed)
return { confirmed }
```

### Option C: Fork for quick parallel recon

For lightweight parallel recon (not full hunting), fork yourself:

```python
Agent({
  subagent_type: "fork",
  prompt: "Recon https://staging.example.test — enumerate endpoints, tech stack, open ports. Report under 200 words.",
})
Agent({
  subagent_type: "fork",
  prompt: "Check https://staging.example.test for common API endpoints (/api, /graphql, /v1, /swagger). Report what responds.",
})
```

## Hunter brief template

Each hunter gets this brief (fill the brackets):

```text
You are running an authorised security assessment of our own system
(scope file names the system owner sign-off).

STEP 0 — READ FIRST:
- skills/shipped/security-team/SKILL.md (safety rules)
- skills/shipped/security-team/harness/vdh/scopes/own-system.example.json (exclusions)
- skills/shipped/security-team/references/cloudflare-audit.md (method)

QUESTION TO RESOLVE: "Does <target> have any <vuln_class> vulnerabilities?"

SCOPE — strictly limited:
- Target: <target URL> only.
- Authorised by the system owner sign-off recorded in the scope file.
- Max 1 request per second. No concurrent requests.
- Staging only (staging.example.test), never production.

FORBIDDEN:
- DoS, rate-limit abuse, social engineering.
- Any host not named above.
- Exfiltration of any data. Stop and report if PII/classified encountered.
- Exploitation beyond minimum PoC (write a marker, never pivot).
- Endpoints: /wp-json/wp/v2/users, xmlrpc.php.

YOUR JOB:
1. Enumerate attack surface relevant to <vuln_class>.
2. Test each surface with minimum-impact payloads.
3. For each candidate: try to DISPROVE it before reporting.
4. Write findings to <output_dir>/findings-<vuln_class>.json.

DELIVERABLES — write ONLY inside <output_dir>/:
- findings-<vuln_class>.json — array of {title, severity, url, evidence, disproved: bool}
- recon-<vuln_class>.md — what was checked, what responded

STYLE RULES:
- Evidence over claims. Every finding carries the request + response.
- "No finding" is valid. Write an empty array, not a fabricated vuln.

DONE IS CHECKED BY: findings-<vuln_class>.json exists and parses as JSON array.
```

## Validator brief template

The validator runs on a **different model** and **cannot file new findings**:

```text
You are validating findings from a security assessment of our own system.
You did NOT produce these findings. Your job is adversarial: try to
disprove each one.

STEP 0 — READ FIRST:
- skills/shipped/security-team/harness/vdh/scopes/own-system.example.json
- <findings file(s) from hunters>

For each finding:
1. Is the evidence real? (Does the URL respond? Is the payload reflected?)
2. Is it in scope? (Check against own-system.example.json excluded classes/endpoints)
3. Could it be a false positive? (WAF, cached response, scanner artifact)

Write: <output_dir>/validated.json — same array with added fields:
  confirmed: true/false, reason: "why confirmed or disproved"

FORBIDDEN: filing new findings, testing new endpoints, any destructive action.

DONE IS CHECKED BY: validated.json exists, every original finding has a verdict.
```

## Model tier routing

| Role | Model | Why |
|------|-------|-----|
| Hunter | sonnet | Bounded tool work, needs to craft payloads and read responses |
| Validator | haiku | Just re-checking URLs and reading evidence — cheapest tier |
| Reporter | haiku | Formatting findings into fix tickets ([`evidence-report.md`](evidence-report.md)) — mechanical |
| Lead (you) | inherited | Orchestration, judgment calls, scope decisions |

## Cost estimate

A 6-class hunt with validation:
- 6 hunters × ~$0.10-0.30 each (sonnet) = $0.60-1.80
- 1 validator × ~$0.02-0.05 (haiku) = $0.02-0.05
- 1 reporter × ~$0.02-0.05 (haiku) = $0.02-0.05
- **Total: ~$0.65-1.90** for a full multi-agent hunt

Compare: running it all inline in one session uses more context and
can't parallelize, costing 2-5× more in wall-clock time.
