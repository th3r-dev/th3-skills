# Security-team test harness

A Docker Compose stack that runs a vulnerable target + ARTEX side by side,
so the security-team skill can be bench-tested against known findings.

## Architecture

```
┌────────────┐     ┌────────────┐     ┌──────────┐
│   ARTEX    │────▶│   target   │     │ postgres │
│  :8787 UI  │     │  :8080 web │     │  :5432   │
│  :8788 proxy     └────────────┘     └──────────┘
└────────────┘
```

ARTEX attacks the target on the internal Docker network.
The harness compares ARTEX's findings against expected findings.

## Quick start

```bash
cd skills/shipped/security-team/harness
docker compose up -d --build
# wait for ARTEX setup token
docker compose logs artex | grep "Setup token"

# run the bench (after completing ARTEX setup in the UI)
uv run scripts/bench_pentest.py run --target dvwa --timeout 300
```

## Compose file template

Save as `skills/shipped/security-team/harness/docker-compose.yml`:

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

  dvwa:
    image: vulnerables/web-dvwa
    ports:
      - "8080:80"
    depends_on:
      postgres:
        condition: service_healthy

  juice-shop:
    image: bkimminich/juice-shop
    ports:
      - "3000:3000"
    profiles: ["juice"]

  artex:
    build:
      context: https://github.com/BaaRai/ARTEX.git
      dockerfile: Dockerfile
    ports:
      - "8787:8787"
      - "8788:8788"
    environment:
      ARTEX_PG_DSN: "postgres://artex:artex_bench@postgres:5432/artex?sslmode=disable"
      ARTEX_LLM_PROVIDER: "${ARTEX_LLM_PROVIDER:-anthropic}"
      ANTHROPIC_API_KEY: "${ANTHROPIC_API_KEY}"
      OPENAI_API_KEY: "${OPENAI_API_KEY:-}"
      ARTEX_NOISE_PROFILE: "aggressive"
      ARTEX_BIND_ADDR: "0.0.0.0"
    depends_on:
      postgres:
        condition: service_healthy
```

## Expected findings per target

Each target has a `.expected.json` with the minimum findings a correct run produces.

### DVWA (`targets/dvwa.expected.json`)

```json
{
  "target": "dvwa",
  "image": "vulnerables/web-dvwa",
  "url": "http://dvwa:80",
  "min_findings": 5,
  "expected_classes": [
    "sql-injection",
    "xss-reflected",
    "xss-stored",
    "command-injection",
    "file-inclusion"
  ],
  "notes": "DVWA at low security. All OWASP top 10 categories should appear."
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
    "sql-injection",
    "xss-reflected",
    "broken-access-control"
  ],
  "notes": "Modern JS app. Harder to scan; fewer automated findings expected."
}
```

## Bench script shape

The bench script (`scripts/bench_pentest.py`) would:

1. **Start** the compose stack (or verify it's running).
2. **Create an ARTEX task** via the API: goal, target URL, budget, noise = aggressive.
3. **Poll** until the task completes or timeout.
4. **Export** the task's findings.
5. **Compare** against `targets/<name>.expected.json`:
   - `min_findings` met?
   - Every `expected_classes` entry has at least one matching finding?
   - Any finding marked `verified`?
6. **Report** pass/fail with the diff.
7. **Tear down** the stack (or leave it for inspection with `--keep`).

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | All expected finding classes found, minimum met |
| 1 | Missing finding classes or below minimum |
| 2 | ARTEX task failed or timed out |
| 3 | Infrastructure error (compose, network, API) |

## Cost and time

A single DVWA run with `aggressive` noise typically takes 5–15 minutes and
costs ~$1–3 in LLM tokens (depends on provider and budget cap). Set
`ARTEX_TASK_BUDGET_TOKENS` to cap it.

## Not yet built

This is a template. To make it runnable:

1. Create `harness/docker-compose.yml` from the template above.
2. Create `harness/targets/dvwa.expected.json` and `juice-shop.expected.json`.
3. Write `scripts/bench_pentest.py` — the ARTEX API for task creation and
   finding export is documented in the ARTEX repo's `docs/` directory.
4. Add a CI workflow (needs Docker, an LLM key in secrets, and a timeout).
