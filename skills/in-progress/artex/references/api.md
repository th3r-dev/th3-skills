# ARTEX API

REST + SSE under `/api`. All routes except `/api/health` and `/api/auth/*` need
`Authorization: Bearer <token>`. The token comes from login and is a 7-day JWT signed by
`keys/jwt.key`.

## Auth

```bash
BASE=http://127.0.0.1:8787

curl -s $BASE/api/health
curl -s $BASE/api/auth/status

# first run only: the setup token is printed at startup (and in the startup log)
curl -s -X POST $BASE/api/auth/init \
  -H 'Content-Type: application/json' \
  -d '{"password":"<new-password>","setup_token":"<setup-token>"}'

# log in; the break-glass user name is ARTEX
TOKEN=$(curl -s -X POST $BASE/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"ARTEX","password":"<password>"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')

curl -s -H "Authorization: Bearer $TOKEN" $BASE/api/tasks
```

Other auth routes: `POST /api/auth/change-password`, `POST /api/auth/logout`.

## Create a task

`POST /api/tasks` — JSON body of `createTaskReq`. Only `description` and `goal` are required in
practice (an empty description becomes "Unnamed task").

```bash
curl -s -X POST $BASE/api/tasks \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "name": "staging web proof",
    "description": "Staging web app (web_api profile); test account in credentials",
    "goal": "Prove whether an unauthenticated visitor can read another customer order on /api/orders/{id}. Success = the record captured as evidence (POE 3+).",
    "company_ids": [1],
    "task_mode": "goal",
    "coverage_enabled": true,
    "target_gate": true,
    "turbo": false,
    "timeout_seconds": 3600,
    "plan_heartbeat_seconds": 600,
    "seed_first_intent": false,
    "intercept_rules": [
      {"enabled": true, "action": "allow", "kind": "domain_suffix", "pattern": "staging.example.test", "note": "the only allowed host"},
      {"enabled": true, "action": "block", "kind": "cidr", "pattern": "0.0.0.0/0", "note": "everything else is out of scope"}
    ],
    "credentials": [{"domain": "staging.example.test", "username": "tester", "password": "", "note": "test account"}]
  }'
```

Body fields: `name`, `description`, `goal`, `category_id`, `company_ids`, `llm_profile_ids`,
`llm_rotate`, `timeout_seconds`, `plan_heartbeat_seconds` (floor 600), `plan_quiet_mode`,
`target_gate`, `turbo` (omitted = on), `seed_first_intent`, `coverage_enabled`, `task_mode`,
`coverage_profile`, `coverage_risk_classes`, `intercept_rules`, `credentials`, `source_task_ids`.
The response carries the task id (`id`); read it as the task's `id` field.

Task read/control:

| Method & path | Use |
|---|---|
| `GET /api/tasks`, `GET /api/tasks/{id}` | list / detail (terminal status: `done`, `failed`, `timeout`) |
| `POST /api/tasks/{id}/control` | `{"action":"pause"}` \| `resume` \| `cancel` (and `resume_planning`) |
| `PATCH /api/tasks/{id}` | edit fields |
| `PUT /api/tasks/{id}/llm` | profile chain and rotation |
| `GET /api/tasks/{id}/llm/resolution` | which profile an intent resolves to |
| `POST /api/tasks/{id}/extend`, `DELETE /api/tasks/{id}/timeout` | time budget |
| `DELETE /api/tasks/{id}` | delete a finished task |
| `GET /api/tasks/{id}/outcome`, `/egress`, `/coverage`, `/coverage-graph` | results and coverage |

Intent control inside a task: `POST /api/tasks/{id}/intents/{iid}/control`,
`.../messages`, `.../rerun`; batch controls under `/api/tasks/control/batch`.

## Scope, goals, constraints, rules

| Path | Use |
|---|---|
| `GET/POST /api/tasks/{id}/scope`, `DELETE .../scope/{sid}` | task scope rows |
| `GET/POST /api/tasks/{id}/path-scope` | path-level scope |
| `GET/POST /api/tasks/{id}/goals`, `PATCH/DELETE .../goals/{gid}` | goals (the planner reads them) |
| `GET/POST /api/tasks/{id}/constraints` | constraints |
| `GET/POST /api/tasks/{id}/intercept-rules` | **target** rules for this task (`block` / `allow`) |
| `POST /api/tasks/{id}/intercept-rules/{rid}/toggle` | enable/disable |
| `GET /api/tasks/{id}/target-pins`, `POST .../{pid}/revoke` | pinned approved targets |
| `GET/POST /api/intercept/rules` | global tool-call rules (`allow` / `ask` / `deny`, `string` / `regex` / `argv`) |
| `GET/POST /api/asset-intercept/rules` | global target rules |
| `GET/POST /api/companies`, `POST /api/companies/{id}/scope` | companies and their scope |

Approvals: `GET /api/intercept/pending`, `POST /api/intercept/pending/{id}/decide`,
`POST /api/intercept/pending/batch-decide`, `POST /api/intercept/pending/{id}/always-allow`,
`GET /api/intercept/history`, `GET /api/intercept/history/{id}/execution`,
`GET /api/intercept/task/{taskID}`.

## Findings

| Method & path | Use |
|---|---|
| `GET /api/exploration/findings?task={id}` | findings of one task (bare array; `?page=&limit=` for `{items,total}`) |
| `GET /api/exploration/findings` | global findings table (survives task deletion) |
| `GET /api/exploration/findings/{id}` | detail (includes the `report` Markdown) |
| `PATCH /api/exploration/findings/{id}` | edit status / report state / fields |
| `POST /api/exploration/findings/bulk-status` | bulk triage status |
| `POST /api/exploration/findings/bulk-report-state` | bulk report state |
| `GET /api/exploration/findings/export` | export |
| `POST /api/exploration/findings/{id}/deepen` | ask for deeper exploitation |
| `GET/POST /api/exploration/findings/{id}/retests` | retests (`reproduced` / `fixed` / `inconclusive`) |
| `GET /api/exploration/findings/{id}/lineage`, `/traffic` | evidence lineage and bound traffic |
| `GET /api/exploration/findings/stats`, `/groups`, `/asset-tree` | dashboards |

Finding JSON keys (from `FindingDTO`): `id`, `finding_id`, `name`, `vulnclass`, `cwe`,
`severity`, `status`, `report_state`, `summary`, `evidence`, `report`, `poe_level`,
`verification_status`, `verification_note`, `traffic_count`, `traffic_bindings`, `assets`,
`task_id`, `ts`.

## Health, traffic, logs

| Method & path | Use |
|---|---|
| `GET /api/health` | liveness (no auth) |
| `GET /api/traffic`, `GET /api/traffic/hosts`, `GET /api/traffic/exchange` | recorded traffic |
| `POST /api/traffic/ingest` | ingest a browser capture (extension) |
| `POST /api/traffic/replay` | replay a stored request |
| `GET /api/logs/history`, `GET /api/logs/stream` (SSE) | backend log |
| `GET /api/llm/context/summary?days=30&top=20` | LLM context usage |
