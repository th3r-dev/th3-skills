# Blue-team wording

The defensive vocabulary, the detection artefacts to produce after a finding, and how each ARTEX
control maps to a detection or an audit record.

## Detection engineering

- **Telemetry** — raw logs: EDR, NDR, firewall, proxy, WAF, IdP, cloud audit, DNS, application.
- **SIEM** (correlate) · **SOAR** (automated response) · **XDR / EDR / NDR**.
- **Detection-as-code** — rules in version control: **Sigma** (log SIEM), **YARA** (files/memory),
  **Suricata** (network), WAF rules, cloud policy rules.
- **Alert triage** — true positive / false positive / true negative / false negative; **tuning**
  to cut noise.
- **Detection coverage** — rules mapped to ATT&CK techniques; **detection gap** — uncovered
  technique.
- **Metrics** — MTTD (detect), MTTA (acknowledge), MTTR (remediate / respond), dwell time.

A detection note for a finding (append to the fix ticket):

```text
Rule:     web-01 — SQLi boolean probe on /api/orders (Sigma / WAF)
Telemetry: WAF log + application access log
ATT&CK:   T1190 (Exploit Public-Facing Application)
Trigger:  two responses to the same request with boolean-response variance, or a 5xx / delay above baseline
Triage:   true positive if repeated from one source within 5 minutes → escalate
Response: containment (block source, rotate credentials), then verify the fix
```

| Rule shape | Matches | Example |
|---|---|---|
| Sigma | log fields | same endpoint, alternating response size per request from one IP |
| Suricata / NDR | packet content | UNION SELECT or boolean probe pattern in the query string |
| WAF | HTTP request | `' OR 1=1`, `UNION SELECT`, `--` in parameters |
| YARA | files | a webshell marker dropped by the exploit |

## IOC, IOA and TTP

| Term | Meaning | Durability |
|---|---|---|
| **IOC** | indicator of compromise (hash, IP, domain) | low — short-lived |
| **IOA** | indicator of attack (behaviour) | medium |
| **TTP** | tactic, technique, procedure | high — the behaviour to build a detection on |

Threat intelligence products: strategic, tactical, operational, technical; **STIX/TAXII**, **TLP**
(clear/green/amber/red).

## Triage

`true positive` (the alert is real) · `false positive` (benign) · `true negative` (no alert, no
attack) · `false negative` (no alert, real attack). A red-team finding's `false_positive` status
and a detection's `false positive` are the same phrase on opposite sides — keep the context.

## Incident response lifecycle

NIST SP 800-61: preparation → detection & analysis → **containment** (isolate host, disable
account, revoke token, block IP/domain/hash) → **eradication** (remove persistence, patch) →
recovery → post-incident review / lessons learned. **Playbook / runbook** per scenario;
**tabletop** exercise; **chain of custody** for forensic artefacts (disk image, memory capture,
timeline).

## ARTEX controls and detections

| Blue-team control | ARTEX place |
|---|---|
| Preventive control (tool calls) | **Intercept rules** — `allow` / `ask` / `deny`; `string` / `regex` / `argv` prefix |
| Preventive control (targets) | **Asset interception** `block` rules (`domain_suffix`, `cidr`, …), **target gate** + pins |
| Auto-approval with audit | **Turbo** → `decided_by: turbo`; every decision in `/api/intercept/history` |
| Blast-radius limit | **Budgets** (task / intent tokens and turns), **noise governor** (`quiet` / `balanced`), sandbox + egress proxy scope check |
| Prompt-injection defence | **Untrusted-output boundary** (nonce-tagged tool output), **antipoll** guard |
| Telemetry | **Tool Execution** (every Bash/MCP call), **LLM Recording** (every model call), **Traffic** (HTTP), **Logs** (`/api/logs/history`) |
| Audit trail | Approval records, task sessions, finding lineage, traffic bindings |
| Response analogue | task pause / intent cancel / kill with cause; `steer_work`; **Workspace** notes; backups (`scripts/backup.sh` + `keys/`) |
| Verification of a fix | finding **retests** (`reproduced` / `fixed` / `inconclusive`) |

## Purple-team loop

1. ARTEX finds and proves an issue (finding with POE ≥ 3).
2. Write the detection rule for the technique; add it to the SIEM / WAF / NDR repo.
3. Fix the issue through the normal engineering path.
4. Re-run the ARTEX retest — verdict `fixed`.
5. Re-run the attack that the rule detects — the alert must fire; if it does not, that is a
   detection gap, record it and tune.

## Safety gate

This is for the team's own systems with written sign-off; never a third-party target. Detection
notes and rules belong in the fix ticket, never in a public report without the owner's approval.
