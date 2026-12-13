# Vulnerability Discovery Harness (VDH)

Scan your own site for vulnerabilities. Inspired by [Cloudflare's VDH pattern](https://blog.cloudflare.com/build-your-own-vulnerability-harness/) — recon → hunt → validate → report, with SQLite for state so stages resume after a crash.

## Quick start

```bash
# full pipeline against a target you own
uv run skills/shipped/security-team/harness/vdh/vdh.py run --target https://your-site.com

# or stage by stage
uv run skills/shipped/security-team/harness/vdh/vdh.py recon --target https://your-site.com --db run.db
uv run skills/shipped/security-team/harness/vdh/vdh.py hunt --db run.db
uv run skills/shipped/security-team/harness/vdh/vdh.py validate --db run.db
uv run skills/shipped/security-team/harness/vdh/vdh.py report --db run.db
```

## Tools used

The harness uses whatever you have installed and skips the rest:

| Tool | What it does | Install |
|------|-------------|---------|
| curl | HTTP headers, reachability (always available) | built-in |
| nmap | Port/service scan | `brew install nmap` |
| nuclei | Template-based vuln scanner | `go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest` |
| nikto | Web server scanner | `brew install nikto` |

## Architecture

```
recon ──► hunt ──► validate ──► report
  │         │         │           │
  └─────────┴─────────┴───────────┘
                 SQLite
```

All state lives in one SQLite file. Each stage reads from and writes to it, so you can re-run any stage, resume after a crash, or add new tools without touching the others.

## Authorised targets only

This harness runs real scanners. Only point it at systems you own or have written permission to test.
