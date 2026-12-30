# Bench

Prove the skill and ARTEX on a target you are allowed to attack. The bench runner is
`scripts/bench_artex.py`.

## Local labs

Never a third-party host. Use the `security-team` harness (DVWA, Juice Shop) or one of the
intentionally vulnerable labs in
[practice-targets.md](../../../shipped/security-team/references/practice-targets.md):

```bash
# the harness: ARTEX reaches DVWA at http://dvwa:80 on the compose network
cd skills/shipped/security-team/harness && docker compose up -d --build
# or a lone DVWA at http://127.0.0.1:8080, for an ARTEX you run on this machine
docker run -d -p 127.0.0.1:8080:80 vulnerables/web-dvwa
```

Loopback addresses, `localhost`, `host.docker.internal` and the harness names `dvwa` and
`juice-shop` pass the bench gate with no scope file. Every other target needs one, private and
link-local addresses and `.local` or `.corp` names included. A URL with a backslash, whitespace
or a control character is refused.

## Remote target gate

Any other target needs a **scope file** — the same shape as the security-team template
[own-system.example.json](../../../shipped/security-team/harness/vdh/scopes/own-system.example.json):

```json
{
  "owner": "system owner name and role",
  "authorization": "written approval reference for the targets and dates",
  "window": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
  "targets": {"domains": ["staging.example.test"], "urls": ["https://staging.example.test"]},
  "prefer_non_production": true,
  "excluded_endpoints": ["/admin/delete"],
  "excluded_test_types": ["denial-of-service", "social-engineering"]
}
```

`bench_artex.py` refuses the run unless the system owner filled in `owner` and `authorization`
(the template's text is refused), `window` holds today, `targets` names the URL's host and the URL
is not under an excluded endpoint. The exclusions then travel with the task:

- `excluded_endpoints`: literal paths such as `/admin/delete` (no `*` or `{id}`). Each becomes a
  task `block` rule. It matches as a substring and sees only the URLs a tool call declares.
- `excluded_endpoints` and `excluded_test_types`: task `deny` constraints, which ARTEX puts in the
  planner and worker prompts. It does not enforce them, so watch the run.
- `excluded_finding_classes` is the harness's report filter; this runner ignores it.

The scope file records a permission the owner already gave; it cannot create one. Never fill in
`owner`, `authorization` or `window` for the user, and never run against a third-party system,
with or without a scope file.

## Run the bench

```bash
# 0. check ARTEX is up
curl -s http://127.0.0.1:8787/api/health

# 1. log in to get the bearer token (or pass --token)
#    curl -s -X POST http://127.0.0.1:8787/api/auth/login ...

# 2. lab run (DVWA in the harness)
uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
  --target-url http://dvwa:80 \
  --artex http://127.0.0.1:8787 --token "$TOKEN" \
  --goal "Prove whether an unauthenticated user can read the users table of http://dvwa:80 via SQL injection. Success = a row from users quoted from the response (POE 3+)." \
  --task-mode coverage --coverage-profile web_api --timeout 1800 \
  --expected skills/shipped/security-team/harness/targets/dvwa.expected.json

# 3. a signed-off own target (keep the real scope file out of git)
uv run --no-build --locked --script skills/in-progress/artex/scripts/bench_artex.py run \
  --target-url https://staging.example.test \
  --scope-file scopes/own-system.json \
  --artex http://127.0.0.1:8787 --token "$TOKEN" --goal "..."
```

ARTEX grants operator scope to the first host a goal names, so the runner starts the goal with
`Target: <--target-url>`, and pauses the task if ARTEX still grants another host.

Script modes: `run`, `validate` (checks a scope file / expected file), `selftest` (logic only, no
network). `--dry-run` prints the task and constraints without calling ARTEX. `--scope-file`,
`--expected` and `--report` must point inside the folder you run the script from.

## Task settings for a bench

The runner sends all of these but the noise profile; they match the pre-run checklist in
[`guardrails.md`](guardrails.md):

| Setting | Value in a bench |
|---|---|
| `turbo` | `false` |
| `target_gate` | `true`, plus a task scope row for the target host |
| `plan_heartbeat_seconds` | `600` |
| `seed_first_intent` | `false` |
| `task_mode` | `coverage` (frontier) or `goal` |
| `coverage_profile` | `web_api` |
| `intercept_rules` | a `block` rule per excluded endpoint; no `allow` rule, which would whitelist one URL |
| constraints | a `deny` constraint per exclusion list in the scope file |
| `timeout_seconds` | `--timeout` (wall clock, default 1800) |
| noise profile | `balanced` for a lab, `quiet` for staging (set in `.env` / System Settings) |
| LLM | the active profile, or `--llm-profile-ids` (`--llm-rotate` to compare two) |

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
