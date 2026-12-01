# Reference Containerfiles

Starting points that pass `security-audit/scripts/audit.py`. Replace `<digest>` with the current digest
(`podman pull <image>` then `podman image inspect --format '{{.Digest}}' <image>`).

## Python (pip)

```dockerfile
FROM docker.io/library/python:3.12-slim@sha256:<digest> AS build
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install --prefix=/install -r requirements.txt
COPY src/ ./src/

FROM gcr.io/distroless/python3-debian12:nonroot@sha256:<digest>
WORKDIR /app
COPY --from=build /install /usr/local
COPY --from=build /app/src ./src
ENV PYTHONPATH=/usr/local/lib/python3.12/site-packages
USER 65532:65532
EXPOSE 8000
HEALTHCHECK CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
ENTRYPOINT ["python", "-m", "src.main"]
```

## Node.js

```dockerfile
FROM docker.io/library/node:22-slim@sha256:<digest> AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

FROM gcr.io/distroless/nodejs22-debian12:nonroot@sha256:<digest>
WORKDIR /app
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
USER 65532:65532
EXPOSE 3000
HEALTHCHECK CMD ["/nodejs/bin/node", "-e", "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1))"]
CMD ["dist/server.js"]
```

## Go (static binary)

```dockerfile
FROM docker.io/library/golang:1.23@sha256:<digest> AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot@sha256:<digest>
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
HEALTHCHECK NONE
ENTRYPOINT ["/app"]
```

## .containerignore

```
.git
.env*
node_modules
__pycache__
dist
coverage
*.log
```
