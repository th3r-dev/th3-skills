# Server tools: what to use, and why

Boring, packaged, documented tools. One per job; the alternative is there for when the project already uses it.

| Job | Default | Alternative | Why the default |
|---|---|---|---|
| First boot | cloud-init (`#cloud-config`) | the provider's user-data shell script | every cloud and most VPS providers read it; declarative; runs once |
| Ongoing config | Ansible playbook in git | Salt, Pyinfra; NixOS for the whole box | agentless (ssh only), idempotent, readable YAML |
| Provision the VM | the provider console / CLI | Terraform / OpenTofu | out of scope here; one server rarely needs IaC on day one |
| SSH | OpenSSH with `ed25519` keys, drop-in config | Tailscale SSH / a bastion | `sshd_config.d/` keeps distro upgrades from overwriting your changes |
| Firewall | `ufw` (Debian/Ubuntu), `firewalld` (RHEL) | raw `nftables` | the distro default; simple allow-lists |
| Brute force | fail2ban, `sshd` jail, systemd backend | CrowdSec | packaged everywhere; a key-only sshd makes it noise reduction, not the defense |
| Security updates | `unattended-upgrades` / `dnf-automatic` | Livepatch / kpatch for the kernel | packaged, security-only by default |
| Time | `systemd-timesyncd` / `chrony` | — | TLS, logs, TOTP all need a correct clock |
| Containers | Podman + Quadlet (rootless) | Docker Engine + Compose | daemonless, rootless, systemd-native; see the containers `server` sub-skill |
| Reverse proxy | Caddy | Traefik, nginx + certbot | automatic HTTPS and HTTP/3 with a three-line config |
| Backups | restic (to object storage or a second host) | BorgBackup | encrypted, deduplicated, many backends; test restores |
| Uptime | Uptime Kuma (off the box) or a hosted pinger | Gatus | it must run somewhere else, or it dies with the server |
| Metrics | node_exporter → Prometheus → Grafana | Netdata, Beszel | the standard exporter; bind to `127.0.0.1` / a private network |
| Logs | journald (persistent) | Loki + Promtail / Vector | already there; ship off-box when there is more than one server |
| Baseline check | `server_audit.py` (this skill) | Lynis, CIS Benchmark for the distro | the audit covers the takeover risks; Lynis / CIS go wider |

## Gotchas

- **Docker vs ufw**: Docker's iptables DNAT runs before ufw, so `-p 5432:5432` is public whatever `ufw` says. Publish on `127.0.0.1`, or filter in the `DOCKER-USER` chain. Never set `"iptables": false`.
- **sshd drop-in order**: the first value wins in `sshd_config`, and `Include /etc/ssh/sshd_config.d/*.conf` comes first, so a file named `10-…` beats a cloud image's `50-cloud-init.conf`. Check with `sshd -T`, not by reading the files.
- **Ubuntu 24.04 socket activation**: `ssh.socket` owns the port; a `Port` change needs `systemctl daemon-reload && systemctl restart ssh.socket`.
- **Rootless ports**: ports below 1024 need `net.ipv4.ip_unprivileged_port_start=80`.
- **fail2ban on journald-only systems**: set `backend = systemd`, or it watches a log file that never appears.

Sources: CIS Benchmarks (per distro); DigitalOcean "Recommended Security Measures to Protect Your Servers"; Docker docs "Packet filtering and firewalls"; the cloud-init docs; `sshd_config(5)`.
