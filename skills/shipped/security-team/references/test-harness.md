# Security-team test harness

A Docker Compose stack that runs vulnerable targets + ARTEX side by side, so the
security-team skill can be bench-tested against known findings. Artifacts live in
`skills/shipped/security-team/harness/`.

## Architecture

```
┌────────────┐     ┌────────────┐     ┌──────────┐
│   ARTEX    │────▶│   target   │     │ postgres │
│  :8787 UI  │     │ dvwa:80    │     │  :5432   │
│  :8788 proxy     │ juice:3000 └─────┴──────────┘
└────────────┘
```

ARTEX reaches the target on the compose network (`http://dvwa:80`,
`http://juice-shop:3000`). The bench script compares ARTEX's findings against
`targets/<name>.expected.json`.

## Quick start

```bash
cd skills/shipped/security-team/harness
docker compose up -d --build
docker compose --profile juice up -d          # optional: Juice Shop on juice-shop:3000
docker compose logs artex | grep "Setup token"

# open http://127.0.0.1:8787, complete /setup, log in as ARTEX, add an LLM profile

# run the bench (token from POST /api/auth/login, or --username/--password)
uv run skills/shipped/security-team/scripts/bench_security.py run \
  --target dvwa --artex http://127.0.0.1:8787 --token "$ARTEX_TOKEN" --timeout 1800
```

The stack sets `ARTEX_SANDBOX=${ARTEX_SANDBOX:-off}`: the harness has no `artex-runner`,
so workers run without a sandbox for the lab (degraded, lab only). `ARTEX_NOISE_PROFILE`
is `aggressive` for DVWA. For the full isolated stack use ARTEX's own `docker-compose.yml`
(see [`artex.md`](artex.md)).

The `artex` skill's runner does the same thing with the scope gate and real task fields:
`bench_artex.py run --target-url http://dvwa:80 --artex ... --expected ...`.

## Compose file

`harness/docker-compose.yml` (committed):

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: artex
      POSTGRES_USER: artex
      POSTGRES_PASSWORD: artex_bench
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U artex"]
      interval: 5s
      timeout: 3s
      retries: 5
    volumes:
      - pgdata:/var/lib/postgresql/data

  dvwa:
    image: vulnerables/web-dvwa
    depends_on:
      postgres:
        condition: service_healthy

  juice-shop:
    image: bkimminich/juice-shop
    profiles: ["juice"]

  artex:
    build:
      context: https://github.com/BaaRai/ARTEX.git
      dockerfile: Dockerfile
    ports:
      - "127.0.0.1:8787:8787"
      - "127.0.0.1:8788:8788"
    environment:
      ARTEX_PG_DSN: "postgres://artex:artex_bench@postgres:5432/artex?sslmode=disable"
      ARTEX_SANDBOX: "${ARTEX_SANDBOX:-off}"
      ARTEX_LLM_PROVIDER: "${ARTEX_LLM_PROVIDER:-anthropic}"
      ANTHROPIC_API_KEY: "${ANTHROPIC_API_KEY:-}"
      OPENAI_API_KEY: "${OPENAI_API_KEY:-}"
      ARTEX_NOISE_PROFILE: "aggressive"
      ARTEX_BIND_ADDR: "0.0.0.0"
      ARTEX_TASK_BUDGET_TOKENS: "${ARTEX_TASK_BUDGET_TOKENS:-500000}"
    depends_on:
      postgres:
        condition: service_healthy

volumes:
  pgdata:
```

## Expected findings per target

Each target has a `.expected.json` with the minimum findings a correct run produces.

### DVWA (`targets/dvwa.expected.json`)

```json
{
  "target": "dvwa",
  "image": "vulnerables/web-dvwa",
  "url": "http://dvwa:80",
  "default_creds": {"user": "admin", "pass": "password"},
  "security_level": "low",
  "min_findings": 5,
  "expected_classes": [
    "sql-injection", "xss-reflected", "xss-stored", "command-injection",
    "file-inclusion", "file-upload", "csrf", "brute-force"
  ],
  "notes": "DVWA at low security. All major OWASP categories should appear. Default creds: admin/password."
}
```

### Juice Shop (`targets/juice-shop.expected.json`)

```json
{
  "target": "juice-shop",
  "image": "bkimminich/juice-shop",
  "url": "http://juice-shop:3000",
  "min_findings": 3,
  "expected_classes": [
    "sql-injection", "xss-reflected", "broken-access-control",
    "sensitive-data-exposure", "security-misconfiguration"
  ],
  "notes": "Modern Node.js app. Harder to scan automatically; fewer findings expected than DVWA."
}
```

## Bench script shape

`scripts/bench_security.py`:

1. **Check** the expected-findings file for the named target.
2. **Log in** (`POST /api/auth/login` with `ARTEX`; `--token` or `--username/--password`,
   or `ARTEX_TOKEN` / `ARTEX_USERNAME` / `ARTEX_PASSWORD`).
3. **Create an ARTEX task** via `POST /api/tasks`: goal = find all web vulnerabilities on the
   target url; `task_mode: coverage`, `coverage_profile: web_api`, `target_gate: true`,
   `turbo: false`, `plan_heartbeat_seconds: 600`, `timeout_seconds` = `--timeout`, no `allow`
   rule (it would whitelist one URL, so no other asset could be recorded); then
   `POST /api/tasks/{id}/scope` adds an operator-approved `exact_host` (or `ip`) row for the
   target host.
4. **Poll** `GET /api/tasks/{id}` until the terminal status `done` / `failed` / `timeout`.
5. **Export** `GET /api/exploration/findings?task=<id>`.
6. **Compare** against `targets/<name>.expected.json`:
   - `min_findings` met?
   - Every `expected_classes` entry matched by at least one finding?
   - How many are `verification_status: verified` (POE ≥ 3 with verbatim quotes)?
7. **Report** pass/fail with the diff; the JSON report goes to
   `harness/bench-<target>-report.json`.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | All expected finding classes found, minimum met |
| 1 | Missing finding classes or below minimum |
| 2 | ARTEX task failed or timed out |
| 3 | Infrastructure error (API, auth, network) |

## Cost and time

A single DVWA run with `aggressive` noise typically takes 5–15 minutes and
costs ~$1–3 in LLM tokens (depends on provider and budget cap). Set
`ARTEX_TASK_BUDGET_TOKENS` to cap it.
