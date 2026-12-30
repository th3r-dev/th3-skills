# ARTEX setup and usage

[ARTEX](https://github.com/BaaRai/ARTEX) — autonomous penetration testing that keeps
its receipts. AGPL-3.0. The `artex` skill is the detailed companion (prompting, guardrails,
red/blue wording, bench runner); this page is the setup facts.

## Requirements

- Docker and Docker Compose (or Go + Node for a source build)
- An LLM API key: `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`, or local Ollama, or a saved
  LLM profile in the UI
- PostgreSQL (bundled in the compose stack)

## Quick start

```bash
git clone https://github.com/BaaRai/ARTEX.git
cd ARTEX
cp .env.example .env          # set POSTGRES_PASSWORD and ARTEX_RUNNER_TOKEN (openssl rand -hex 32)

# build the two images the compose file uses and the two the runner spawns per task
docker compose build artex artex-runner
docker compose --profile build-only build artex-worker artex-egress-proxy
docker compose up -d
docker compose logs artex | grep "Setup token"

# open http://127.0.0.1:8787, paste the setup token at /setup, log in as ARTEX
```

The `--profile build-only` build is required: a plain `docker compose up -d --build` skips
`artex-worker` and `artex-egress-proxy`, and the first task then fails with
`No such image: artex-egress-proxy:local`. Add the LLM key in `.env` or under
**AI & Tools → LLM** in the UI.

## Key environment variables

| Variable | Values | Default |
|---|---|---|
| `ARTEX_LLM_PROVIDER` | `anthropic`, `openai`, `openai-responses`, `ollama`, `bedrock-gateway` | inferred from the key that is set (`ANTHROPIC_API_KEY` → anthropic, `OPENAI_API_KEY` → openai) |
| `ARTEX_LLM_MODEL`, `ARTEX_LLM_BASE_URL` | model id, endpoint | per provider; Ollama `llama3.2` |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` | key | none — not required for Ollama or a UI profile |
| `ARTEX_SECRET_KEY` | 32-byte base64/hex | `keys/secret.key`, generated on first start |
| `ARTEX_PG_DSN` | PostgreSQL DSN | assembled from `POSTGRES_*` in compose |
| `ARTEX_BIND_ADDR` | `127.0.0.1` or `0.0.0.0` | `127.0.0.1` |
| `ARTEX_RUNNER_TOKEN` | shared secret | required by `docker-compose.yml` |
| `ARTEX_SANDBOX` | `required` or `off` (degraded, loud warning) | `required` |
| `ARTEX_LANDLOCK` | `enforce`, `required`, `off` | `enforce` |
| `ARTEX_TASK_BUDGET_TOKENS` / `_TURNS` / `_COST` | integers | none |
| `ARTEX_INTENT_BUDGET_TOKENS` / `_TURNS` | integers | worker estimate, 50,000 / 10 |
| `ARTEX_NOISE_PROFILE` | `off`, `quiet`, `balanced`, `aggressive` | `off` |
| `ARTEX_UNTRUSTED_BOUNDARY` | `0` / `false` / `off` / `no` disables | **on** |
| `ARTEX_TARGET_BACKOFF` | `0` / `false` / `off` / `no` disables | on with traffic capture |

`ARTEX_CONFIG` selects a `config.json`; when unset the server uses `./config.json` or the
one next to the binary. The process prints one `[config] snapshot {...}` line at startup —
the authoritative record of the effective configuration. Full precedence table:
`docs/OPS.md` in the ARTEX repo.

## Ports

| Port | Service |
|---|---|
| **8787** | web UI + REST/SSE API (the UI is embedded in the Go binary) |
| **8788** | recording MITM proxy — evidence capture |
| **8789** | `artex-runner` execution API, internal to compose (not published) |
| **5432** | PostgreSQL, internal to compose (not published) |

For a bench or a second instance pick free ports: `./artex -addr 127.0.0.1:8790 -proxy 127.0.0.1:8791`.
Keep the host: a bare `:8790` puts the panel on every interface.

## Approval gates

Set these before the first task:

- **Intercept rules** (tool calls) — `allow` / `ask` / `deny` rules on `string`, `regex` or the
  `argv` exact simple-command prefix (`/api/intercept/rules`).
- **Asset interception** (targets) — `block` / `allow` rules on `exact_domain`,
  `fuzzy_domain`, `domain_suffix`, `exact_ip`, `fuzzy_ip`, `cidr`, `exact_url`, `fuzzy_url`.
- **Target gate** (`target_gate`) — refuses unapproved outbound targets and asks the operator;
  default **on** for tasks with `company_ids` or `intercept_rules`, off otherwise.
- **Turbo** (`turbo`) — auto-accepts approvals as `decided_by: turbo`; omitted = **on**.
  Send `"turbo": false` for a real assessment. It never overrides `deny`/`block` rules.
- **Untrusted-output boundary** — nonce-framed tool output on by default; leave it on.
- **Noise profile** and **budgets** — rate/backoff per host and token/turn caps.

Every approval decision is recorded in `/api/intercept/history`; pending requests are at
`/api/intercept/pending`.

## Findings

A finding is one row with four separate axes: `severity` (`critical|high|medium|low`),
`status` (triage: `pending|in_progress|confirmed|resolved|fixed|false_positive|ignored|
duplicate|risk_accepted`), `report_state` (`none|submitted|accepted|rejected|duplicate`) and
`verification_status` (`verified|unverified|blocked|not_assessed|false_positive`).

`verified` requires `poe_level >= 3` (actual data extracted) **and** verbatim
`evidence_quotes` from the bound proof/verification response. A lead without quotes stays
`unverified` — do not raise `poe_level` to force `verified`.

The retester re-runs the proof: verdict `reproduced` / `fixed` / `inconclusive`
("Still reproducible / Fixed / Cannot confirm") at
`/api/exploration/findings/{id}/retests`.

## Scanner toolchain (in the Docker image)

nmap, nuclei, httpx, katana, ffuf, dalfox, sqlmap, subfinder, dig, curl, ripgrep, jq, npm,
and Chromium for the browser tools.

## Without Docker

```bash
./install.sh                  # installs Go deps + frontend
./build.sh --release          # or: CGO_ENABLED=0 go build -tags embedui -o artex ./cmd/artex
./start.sh -addr 127.0.0.1:8787 -proxy 127.0.0.1:8788
```

Source development: `go run ./cmd/artex` plus `cd web && npm run dev` (UI on :5173), or
`./dev.sh` (both, traffic proxy on :8788). Dev mode runs agents as the server user — degraded
isolation.

## Backup and verify

```bash
scripts/backup.sh --with-data --keep 30   # database dump + data/ archive
scripts/rotate-secrets.sh                 # rotate secrets
scripts/verify.sh --full                  # repo verification gate
```

Back up the key directory (`keys/`) with the database: without it JWTs cannot be verified
and sealed secrets cannot be decrypted.
