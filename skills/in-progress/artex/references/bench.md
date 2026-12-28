# Bench

Prove the skill and ARTEX on a target you are allowed to attack. The bench runner is
`scripts/bench_artex.py`.

## Local labs

Never a third-party host. Start one of the intentionally vulnerable labs (see
[practice-targets.md](../../../shipped/security-team/references/practice-targets.md)) or use the
`security-team` harness (DVWA, Juice Shop):

```bash
# DVWA on http://127.0.0.1:8080
docker run -d -p 8080:80 vulnerables/web-dvwa
# or the existing harness
cd skills/shipped/security-team/harness && docker compose up -d --build
```

Local hosts (`127.0.0.1`, `localhost`, `::1`, `host.docker.internal`) pass the bench gate with
no scope file.

## Remote target gate

A public host needs a **scope file** — the same shape as the security-team template
[own-system.example.json](../../../shipped/security-team/harness/vdh/scopes/own-system.example.json):

```json
{
  "owner": "system owner name and role",
  "authorization": "written approval reference for the targets and dates",
  "window": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
  "targets": {"domains": ["staging.example.test"], "urls": ["https://staging.example.test"]},
  "prefer_non_production": true,
  "excluded_test_types": ["denial-of-service", "social-engineering"]
}
```

`bench_artex.py` refuses a non-local URL unless the scope file has `owner` and `authorization`,
and the URL's host matches one of `targets`. If the target is someone else's system and you
cannot produce a scope file, stop — do not run.

## Run the bench

```bash
# 0. check ARTEX is up
curl -s http://127.0.0.1:8787/api/health

# 1. log in to get the bearer token (or pass --token)
#    curl -s -X POST http://127.0.0.1:8787/api/auth/login ...

# 2. lab run (DVWA, loopback)
uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
  --target-url http://127.0.0.1:8080 \
  --artex http://127.0.0.1:8787 --token "$TOKEN" \
  --goal "Prove whether an unauthenticated user can read the users table of http://127.0.0.1:8080 via SQL injection. Success = a row from users quoted from the response (POE 3+)." \
  --task-mode coverage --coverage-profile web_api --timeout 1800 \
  --expected skills/shipped/security-team/harness/targets/dvwa.expected.json

# 3. a signed-off own target
uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
  --target-url https://staging.example.test \
  --scope-file /path/to/own-system.json \
  --artex http://127.0.0.1:8787 --token "$TOKEN" --goal "..."
```

Script modes: `run`, `validate` (checks a scope file / expected file),`selftest` (logic only, no
network).

## Task settings for a bench

The runner applies these unless you override them; they match the "Before creating a task"
checklist in [`guardrails.md`](guardrails.md):

| Setting | Value in a bench |
|---|---|
| `turbo` | `false` |
| `target_gate` | `true` |
| `plan_heartbeat_seconds` | `600` |
| `seed_first_intent` | `false` |
| `task_mode` | `coverage` (frontier) or `goal` |
| `coverage_profile` | `web_api` |
| `intercept_rules` | `allow` target host (`domain_suffix` or `exact_url`), `block` everything else (`cidr` `0.0.0.0/0`) |
| `timeout_seconds` | `--timeout` (wall clock, default 1800 for a lab) |
| noise profile | `balanced` for a lab, `quiet` for staging (set in `.env` / System Settings) |
| LLM | one profile (or two + `llm_rotate: true` for a rotation comparison) |

## Reading the result

The runner polls `GET /api/tasks/{id}` until the status is terminal (`done`, `failed`,
`timeout`), then reads `GET /api/exploration/findings?task=<id>`.

Each finding line shows: severity, title/name, class, `poe_level`, `verification_status` and
`status`. With `--expected` it compares against `min_findings` and `expected_classes` (same
shape as the harness `*.expected.json`) and reports PASS/FAIL. A `verified` finding (POE ≥ 3
with verbatim quotes) counts for proof; an unverified lead counts only as coverage.

A bench run is finished when: the task reached a terminal status, the findings were exported with
their evidence, and every finding is either `verified` or explicitly `false_positive` — anything
else is a lead to re-run, not a result.
