# Running containers on one server: why each line is there

What `stack_lint.py` checks, why, and what the reference stack does about it. Rule ids match the lint output.

| Rule | Severity | Why | Quadlet | Compose |
|---|---|---|---|---|
| `privileged` | HIGH | root on the host with every device | drop `--privileged` from `PodmanArgs=`; add one `AddCapability=` | drop `privileged: true`; add one `cap_add` |
| `runtime-socket` | HIGH | whoever reaches the socket controls the host | no `Volume=…/podman.sock` | no `/var/run/docker.sock` mount; use a read-only socket proxy if a tool needs it |
| `secret-in-env` | HIGH | env shows in `inspect`, logs and crash dumps | `Secret=name` + `NAME_FILE=/run/secrets/name` | `secrets:` + `NAME_FILE` |
| `port-all-interfaces` | MEDIUM | Docker's iptables DNAT runs before ufw, so the port is public whatever ufw says (IPv6 too) | `PublishPort=127.0.0.1:8080:80`, or no port and `Network=` | `"127.0.0.1:8080:80"`, or no port; filter in `DOCKER-USER` if it must be public. Never `"iptables": false` |
| `image-unpinned` | MEDIUM | `latest` changes under you; a rollback has nothing to go back to | `Image=…:1.2.3` (`@sha256:` for prod) | same |
| `no-restart` | MEDIUM | a crash leaves it down | `[Service] Restart=always` | `restart: unless-stopped` |
| `no-install` | MEDIUM | not started at boot | `[Install] WantedBy=default.target` (rootless) / `multi-user.target` (rootful) | n/a: the daemon restarts it |
| `no-memory-limit` | MEDIUM | one leak takes the host down | `[Service] MemoryMax=512M` | `deploy.resources.limits.memory` |
| `no-healthcheck` | LOW | "running" is not "working"; ordering and rollback need a health signal | `HealthCmd=` | `healthcheck:` + `depends_on: condition: service_healthy` |
| `no-log-rotation` | LOW | json-file logs grow until the disk is full | journald rotates on its own | `logging.options.max-size: 10m`, `max-file: "3"`, or `log-opts` in `daemon.json` |
| `autoupdate-no-rollback` | LOW | `podman auto-update` rolls back only when systemd learns the new container is healthy | `Notify=healthy` + `HealthCmd=` | n/a |
| `no-autoupdate` | INFO | a choice: auto-update, or Renovate PRs on the pinned tags | `AutoUpdate=registry` | Renovate / a pipeline; Watchtower is archived (Dec 2025) |

## Updates

- **`podman auto-update`**: `podman-auto-update.timer` runs daily. It pulls a new digest for the same tag, restarts the unit, and rolls back if the unit does not reach healthy. Enable it with `systemctl --user enable --now podman-auto-update.timer` and run `podman auto-update --dry-run` first. Keep databases off it (the reference `db.container` has no `AutoUpdate=`): a major version needs a dump and restore.
- **Renovate**: pin tags in the stack files and let Renovate open PRs; the deploy runs on merge. It leaves the change in git history and is reviewed before it ships.
- **Notify only**: Diun tells you a new tag exists and changes nothing.

## Reverse proxy

Caddy in the reference: automatic HTTPS (ACME), HTTP/3 (443/udp), and a Caddyfile of three lines per site. It reaches the app by name on the stack network, so the app publishes no port. Traefik (labels on containers) and nginx (plus certbot) work the same way: one edge container owns 80/443.

## Backups

1. Database: `podman exec db pg_dump -U app -Fc app > /srv/backup/app.dump` (a dump, not a copy of a live data dir).
2. Files: `restic -r <repo> backup /srv/backup ~/.local/share/containers/storage/volumes/caddy-data` on a systemd timer.
3. Keep: `restic forget --keep-daily 7 --keep-weekly 4 --prune`.
4. Test: restore to a scratch dir and `pg_restore --list` it. Write down the date of the last restore you tested.

## Rootless notes

- `loginctl enable-linger <user>` keeps the user's units running after logout and starts them at boot.
- Ports below 1024: `sysctl net.ipv4.ip_unprivileged_port_start=80` (persist it in `/etc/sysctl.d/`).
- Logs: `journalctl --user -u app`. State: `systemctl --user status app`.

Sources: Podman `podman-systemd.unit(5)` and `podman-auto-update(1)`; Docker docs "Packet filtering and firewalls"; the Compose specification.
