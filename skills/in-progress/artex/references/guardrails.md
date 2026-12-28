# Guardrails

Set these **before** the first task. The defaults that surprise people: `turbo` is **on** when
omitted, `target_gate` is on only for scoped tasks, the noise profile is `off` until you set it,
and the untrusted-output boundary is **on**.

## Intercept rules (tool calls)

Global rules under **Guardrails → Interception Rules** (`GET/POST /api/intercept/rules`). A rule
matches a tool call by `tool_name` plus one pattern and decides `allow`, `ask` or `deny`.

| Field | Values |
|---|---|
| `tool_name` | the worker tool (e.g. `Bash`, an MCP tool name) |
| `kind` | `string`, `regex`, or `argv` |
| `pattern` | plain text; a regular expression; or a **JSON array of 1–8 tokens** for `argv` |
| `action` | `allow` \| `ask` \| `deny` |
| `enabled`, `note` | on/off and a human label |

`argv` semantics (Bash only): matches the **exact simple-command prefix**; flags are ignored;
pipelines, redirections, wrappers (`bash -c`, `sudo`, `env`, …) and command substitutions **do
not inherit** an `allow`; `deny`/`ask` inspect every simple command inside wrappers.

| Examples | | | |
|---|---|---|---|
| `deny` · `Bash` · `argv` `["rm","-rf"]` | stop recursive deletes | | |
| `deny` · `Bash` · `argv` `["sqlmap","--os-shell"]` | no OS shell from sqlmap | | |
| `ask` · `Bash` · `string` `--os-shell` | pause for the operator | | |
| `deny` · `Bash` · `regex` `(?i)\bDROP\s+(TABLE\|DATABASE)\b` | no destructive SQL | | |
| `allow` · `Bash` · `argv` `["nmap","-sV"]` | pre-approve a read-only command | | |

Tool configuration and the model judge live at `/api/intercept/tool-config` and
`/api/intercept/judge`.

## Asset interception (targets)

Global rules under **Guardrails → Asset Interception** (`GET/POST /api/asset-intercept/rules`).
These match outbound **targets**, not tool calls. `action` is `block` (or `allow`). `kind`:

| Kind | Pattern example |
|---|---|
| `exact_domain` | `staging.example.test` |
| `fuzzy_domain` | `example.test` (substring) |
| `domain_suffix` | `example.test` (all subdomains) |
| `exact_ip` | `10.0.0.5` |
| `fuzzy_ip` | `10.0.0.` |
| `cidr` | `10.0.0.0/8` |
| `exact_url` / `fuzzy_url` | `https://pay.example.test/live` |

Patterns are canonicalised (lower-case, IDNA, CIDR masked). Task-level target rules use the same
kinds and go into the task's `intercept_rules` (`block` / `allow`), never the global table.

## Target gate

Per task: `target_gate` in the create request; UI `auto` | on | off. **Default: ON when the task
has `company_ids` or `intercept_rules`, OFF otherwise.** When on, an outbound target that is not
in scope is refused and the operator is asked. An approved address is **pinned** to the task:

- `GET  /api/tasks/{id}/target-pins` — list pins
- `POST /api/tasks/{id}/target-pins/{pid}/revoke` — withdraw one
- `POST /api/tasks/{id}/scope` (and `/path-scope`) — add declared scope

Leave `target_gate` alone for a scoped assessment. `false` is an explicit opt-out and should only
be set when the owner asked for it.

## Turbo

Per task: `turbo`. Omitted / null / `true` = **on** (the create sheet also defaults it on).
Turbo auto-accepts approval requests of that task and records them as `decided_by: turbo`.

What Turbo does **not** do:

- it does not override `deny`-matching rules or asset `block` rules;
- it does not auto-approve persistent changes (custom tools, MCP servers, skills);
- it does not widen operator-approved scope, and it does not change the target gate or sandbox egress.

Turn it **off** (`turbo: false`) for any assessment you care about.

## Budgets

| Variable | Scope | Default |
|---|---|---|
| `ARTEX_TASK_BUDGET_TOKENS` | whole task | provider default / none |
| `ARTEX_TASK_BUDGET_TURNS` | whole task | none |
| `ARTEX_TASK_BUDGET_COST` | whole task | none |
| `ARTEX_INTENT_BUDGET_TOKENS` | one intent (one worker run) | worker estimate, 50,000 tokens |
| `ARTEX_INTENT_BUDGET_TURNS` | one intent | worker estimate, 10 turns |

Near a cap the task enters forced wrap-up. Spend persists across restarts, so a restart does not
reset the budget.

## Noise governor

`ARTEX_NOISE_PROFILE=off | quiet | balanced | aggressive` — default **`off`** (strict
passthrough). The profile sets per-host rate, burst, in-flight limit, jitter, 429/503 backoff and
a short GET cache. Use `quiet` or `balanced` for staging; `aggressive` only for a lab you own.

## Untrusted-output boundary

On by default: tool results are framed with per-run nonce markers so output is treated as data,
not instructions (prompt-injection defence). `ARTEX_UNTRUSTED_BOUNDARY=0` (or `false` / `off` /
`no`) disables it — do not disable it for a real target.

## Antipoll guard

Three identical read-only calls make the worker pause for an operator.
`ARTEX_ANTIPOLL_REPEAT` (2–100, default 3).

## Sandbox and egress

- `ARTEX_SANDBOX=required` (default): workers run in the `artex-worker` image through the
  `artex-runner`; without it agents run as the server user (dev only).
- `ARTEX_LANDLOCK=enforce` (default) or `required` (refuse degraded) or `off`.
- Network egress goes through the egress proxy, which checks the task scope. Do not bypass it.
- Shared browser: `-shared-browser` / `ARTEX_SHARED_BROWSER=true`, `-shared-browser-headed` /
  `ARTEX_BROWSER_HEADED=true`, lock timeout `ARTEX_SHARED_BROWSER_LOCK_TIMEOUT` (default 15m).

## Approvals audit

Every decision is recorded with `decided_by` ∈ `human`, `rule`, `model`, `system`, `turbo`.

- `GET /api/intercept/pending` — what is waiting; `POST /api/intercept/pending/{id}/decide`,
  `/api/intercept/pending/batch-decide`, `/api/intercept/pending/{id}/always-allow`.
- `GET /api/intercept/history` and `/api/intercept/history/{id}/execution` — who decided what and
  what ran.
- `GET /api/intercept/task/{taskID}` — rules in force for a task.

## Pre-run checklist

1. Scope file or company scope names the owner and the approval; staging first.
2. `target_gate` left on (`auto`); task `intercept_rules` allow only the target and block the rest.
3. `turbo: false`.
4. Deny rules for destructive commands; `ask` rules for credential-touching tools.
5. Budget caps on the task and intents; `timeout_seconds` set.
6. Noise profile `quiet`/`balanced`; untrusted-output boundary left on; sandbox `required`.
