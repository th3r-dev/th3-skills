# Container image best practices

## Base image

- Smallest base that runs the app: `distroless` or `-slim`, `alpine` only when musl is fine for the stack, `scratch` for static binaries.
- Pin the tag **and** the digest: `python:3.12-slim@sha256:…`. Let Renovate or Dependabot bump the digest.
- Fully qualified names (`docker.io/library/python`): Podman asks which registry for short names.

## Build

- Multi-stage: compilers and dev dependencies stay in the build stage; copy only the artifact out.
- Order layers from least to most often changed: dependency manifests, install, then source.
- One `RUN` per logical step, cleaning its own cache (`--no-cache-dir`, `rm -rf /var/lib/apt/lists/*`, `apk add --no-cache`).
- `--no-install-recommends` on apt. Never `apt-get upgrade` in an image; rebuild on a newer base.
- `COPY`, not `ADD`, unless unpacking a local tar.
- A `.containerignore` / `.dockerignore` that drops `.git`, `node_modules`, `.env`, build output and tests.
- Build secrets through `RUN --mount=type=secret`, never `ARG` / `ENV` (both stay in the image history).
- Cache mounts (`RUN --mount=type=cache,target=/root/.cache/pip`) for faster rebuilds.

## Run

- A non-root `USER` with a fixed UID (`65532` on distroless). The app writes only to a volume or `/tmp`.
- Exec-form `CMD ["app"]` / `ENTRYPOINT` so signals reach PID 1; add `--init` or `tini` if the app spawns children.
- One process per container. Logs to stdout / stderr.
- Config from environment variables; secrets from mounted files or the orchestrator.
- `HEALTHCHECK` when no orchestrator probes the container.
- Run with `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, and add back only what fails.

## Tags and release

- Immutable tags (`1.4.2`, the git SHA). `latest` is for humans, never for a deploy.
- OCI labels: `org.opencontainers.image.source`, `.revision`, `.version`.
- Release images ship with an SBOM (`syft`) and a signature (`cosign sign`); deploys verify it.
- Rebuild on a schedule so base-image fixes land even when the app does not change.
