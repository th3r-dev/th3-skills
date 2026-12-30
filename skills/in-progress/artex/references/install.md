# ARTEX install and configuration

[ARTEX](https://github.com/BaaRai/ARTEX) — self-hosted, LLM-driven penetration testing.
Single Go binary with the Next.js UI embedded; PostgreSQL is the only external dependency.
AGPL-3.0.

## Requirements

- Docker and Docker Compose (or source build: Go + Node.js >= 20.9)
- PostgreSQL (bundled in the Compose stack)
- An LLM key: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, an OpenAI-compatible gateway, or Ollama

## Quick start (Compose, from a checkout)

```bash
git clone https://github.com/BaaRai/ARTEX.git
cd ARTEX
cp .env.example .env
# set POSTGRES_PASSWORD; paste the runner token: openssl rand -hex 32
# optionally set ANTHROPIC_API_KEY or OPENAI_API_KEY
docker compose build artex artex-runner
docker compose --profile build-only build artex-worker artex-egress-proxy
docker compose up -d
docker compose logs artex | grep "Setup token"
```

Open `http://127.0.0.1:8787`, complete `/setup` with the one-time setup token, then log in.
The **build-only images matter**: `artex-worker` and `artex-egress-proxy` are started per task by the
runner. Without them the first task fails with `No such image: artex-egress-proxy:local`.

### Docker Desktop on Windows and macOS

Layer the Desktop overlay; otherwise the `artex` container crash-loops on the agent-isolation
self-test (bind mounts are world-writable in the VM and `chown`/`chmod` are ignored):

```bash
docker compose build artex artex-runner
docker compose --profile build-only build artex-worker artex-egress-proxy
docker compose -f docker-compose.yml -f docker-compose.desktop.yml up -d
```

The overlay swaps `./data`, `./keys` and `./skills` bind mounts for Docker named volumes. Native
Linux does not need it. Keep the same `-f` pair for later `logs`, `up`, `cp` commands.

### Prebuilt GHCR image (no checkout build)

```bash
curl -fsSLO https://raw.githubusercontent.com/BaaRai/ARTEX/main/docker-compose.ghcr.yml
curl -fsSLO https://raw.githubusercontent.com/BaaRai/ARTEX/main/.env.example
cp .env.example .env
docker compose -f docker-compose.ghcr.yml --profile build-only pull
docker compose -f docker-compose.ghcr.yml up -d
docker compose -f docker-compose.ghcr.yml logs artex | grep "Setup token"
```

`ARTEX_IMAGE_TAG` defaults to the pinned release tag; set `latest` or `vX.Y.Z` explicitly.

### From source (dev)

```bash
./dev.sh
# backend :8787 + traffic proxy :8788 + frontend next dev :5173
```

Single binary (embedded UI):

```bash
cd web && npm ci && npm run build:static && cd ..
rm -rf server/webui/dist && mkdir -p server/webui && cp -r web/out server/webui/dist
CGO_ENABLED=0 go build -tags embedui -o artex ./cmd/artex
./start.sh
```

`start.sh` is the supervisor (restarts after a backoff); run `./artex` directly only for debugging.
Run as your own user only for development: without root/Linux agent isolation is degraded and the
UI shows a banner.

## Ports

| Port | Service |
|---|---|
| `8787` | Web UI + REST/SSE API (default bind `127.0.0.1`) |
| `8788` | Recording MITM proxy (traffic capture, CA-verified) |

`ARTEX_BIND_ADDR=0.0.0.0` exposes the UI to the LAN; the setup token still protects the first claim.
Prefer loopback + a reverse proxy or SSH tunnel (`ARTEX_TRUSTED_PROXIES` for proxy CIDRs).

## Environment variables (correct defaults)

| Variable | Values | Default |
|---|---|---|
| `POSTGRES_PASSWORD` | any string (Compose reads `#` and `$$` specially) | `change-me-please` in example |
| `ARTEX_RUNNER_TOKEN` | shared secret panel ↔ runner; `openssl rand -hex 32` | required for sandbox mode |
| `ARTEX_BIND_ADDR` | `127.0.0.1` or `0.0.0.0` | `127.0.0.1` |
| `ARTEX_LLM_PROVIDER` | `anthropic`, `openai`, `openai-responses`, `ollama`, `bedrock-gateway` | from UI/env |
| `ARTEX_LLM_MODEL`, `ARTEX_LLM_BASE_URL`, `ARTEX_LLM_API_KEY` | provider settings | empty |
| `ARTEX_NOISE_PROFILE` | `off`, `quiet`, `balanced`, `aggressive` | **`off`** (strict passthrough) |
| `ARTEX_UNTRUSTED_BOUNDARY` | unset = on; `0`/`false`/`off`/`no` = off | **on** |
| `ARTEX_SANDBOX` | `required`, `off` (explicit degraded) | `required` |
| `ARTEX_LANDLOCK` | `enforce`, `required`, `off` | `enforce` |
| `ARTEX_TASK_BUDGET_TOKENS`, `ARTEX_TASK_BUDGET_TURNS`, `ARTEX_TASK_BUDGET_COST` | integer | provider default / none |
| `ARTEX_INTENT_BUDGET_TOKENS`, `ARTEX_INTENT_BUDGET_TURNS` | integer | worker defaults (50,000 tokens, 10 turns until measured) |
| `ARTEX_ANTIPOLL_REPEAT` | 2–100 | `3` |
| `ARTEX_SHARED_BROWSER` | `true`/`false` | `false` (private headless browser per run) |
| `ARTEX_BROWSER_HEADED` | `true` + `DISPLAY` on host | off (fails start if `DISPLAY` empty) |
| `ARTEX_SHARED_BROWSER_LOCK_TIMEOUT` | Go duration | `15m` |
| `ARTEX_LLM_PRIVATE_ENDPOINTS` | `host:port,...` for local model connection tests | empty |
| `ARTEX_TARGET_USER_AGENT` | string applied by non-`off` noise profiles | empty |
| `ARTEX_TARGET_BACKOFF` | `0`/`false` disables | on with traffic capture |
| `ARTEX_NOT_FOUND_STORM` | `400` default; `0`/`off` disables | `400` |
| `ARTEX_ARCHIVE_STORAGE` | local (default) or `s3` | local |
| `ARTEX_GHIDRA_URL` | sidecar URL (with `docker-compose.ghidra.yml`) | unset |
| `ARTEX_TRUSTED_PROXIES` | CIDRs whose X-Forwarded-For the login limiter trusts | empty |

LLM base URL rule: Anthropic format host **without** `/v1` (`https://api.anthropic.com`), it
appends `/v1/messages`; OpenAI formats base **ends in** `/v1`, they append `/chat/completions`
(or `/responses` for `openai-responses`). OpenAI-compatible gateways use format **OpenAI**.

Startup prints one `[config] snapshot {...}` line with the effective config and a redacted DSN —
this is the authoritative record. Put secrets in env or the UI's LLM page, never in `config.json`.

## Optional sidecars

- **Ghidra static analysis**: `docker compose -f docker-compose.yml -f docker-compose.ghidra.yml up -d`
  (internal network, no egress, binaries analyzed never executed).
- **Shared browser**: `-shared-browser` or `ARTEX_SHARED_BROWSER=true`; live view and Take over /
  Hand back for CAPTCHA, OTP, 2FA from **Function → Browser**. Headed mode for real MFA/WebAuthn
  needs `DISPLAY` or Xvfb/VNC.
- **JEPA world model**: `docs/jepa.md`; off by default.

## Health, logs, backup

```bash
curl http://127.0.0.1:8787/api/health
scripts/backup.sh --with-data --keep 30     # DB dump + data
scripts/backup.sh --help
```

Back up **`keys/`** too: `jwt.key` signs 7-day sessions; `secret.key` (or `ARTEX_SECRET_KEY`) is
AES-256-GCM for API keys, MCP env, credentials and captured auth headers. Without the key,
stored secrets cannot be decrypted. Schema migrations are forward-only; roll back by restoring
the dump into an empty database and running the previous release.

Key rotation: `ARTEX_PG_DSN=... scripts/rotate-secrets.sh --key-dir ./keys` (or inside Compose),
then restart ARTEX. It re-encrypts sealed rows in one transaction before replacing key files
and invalidates all sessions.

## Update

```bash
git pull
docker compose build artex artex-runner
docker compose --profile build-only build artex-worker artex-egress-proxy
docker compose up -d
```

GHCR: run the `--profile build-only pull` command, then `up -d`. Merge changes from the target
release's Compose file into a local copy of it; pulling images alone does not update Compose.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| first task fails `No such image: artex-egress-proxy:local` | build the build-only images (above) |
| container crash-loops `self-test failed ... Bash can create files in /app/data` | Docker Desktop / WSL2 bind mounts; add `-f docker-compose.desktop.yml` or move repo to ext4 |
| UI unreachable from another machine | `ARTEX_BIND_ADDR=0.0.0.0` or tunnel/proxy |
| model connection test fails on local server | add `host:port` to `ARTEX_LLM_PRIVATE_ENDPOINTS` |
| 404 / wrong app on `:8787` | another process holds the port; change `-addr` or stop it (`-addr 127.0.0.1:8790 -proxy 127.0.0.1:8791`) |
