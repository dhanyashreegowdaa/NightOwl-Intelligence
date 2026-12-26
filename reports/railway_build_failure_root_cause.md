# Railway Build Failure — Root Cause Analysis

**Project:** NightOwl Intelligence  
**Repository:** `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (`main`, commit `ec18f58280ccc5610c1c6d7247cbca8962182915`)  
**Railway Project / Service:** `jubilant-contentment` / `NightOwl-Intelligence`  
**Audit Date:** 2026-12-26

---

## 1. Exact Railway Build Error

From the Railway build log supplied during deployment:

```text
2026-12-26T16:21:05.067Z [inf] unpacking archive
2026-12-26T16:21:05.069Z [err] dockerfile invalid: flag '--mount=type=cache,target=/root/.cache/pip' is missing an id argument at Line 21
```

Deployment failed in ~4 seconds during Railway's pre-build Dockerfile validation stage, before any image layers were compiled.

---

## 2. Verified Evidence (Local vs Remote `origin/main`)

| Check | Result |
| --- | --- |
| Local `HEAD` vs `origin/main` | Both at `ec18f58280ccc5610c1c6d7247cbca8962182915` before the fix |
| `git diff origin/main -- Dockerfile .dockerignore railway.json requirements-api.txt` | Empty (identical offending `Dockerfile` committed on GitHub `main`) |
| Tracked deployment files | `.dockerignore`, `Dockerfile`, `compose.yaml`, `frontend/package-lock.json`, `frontend/package.json`, `railway.json`, `requirements-api.txt` |
| Encoding / line endings / ASCII check (pre-fix) | `BOM=False`, `CRLF=0`, `NonAscii=0`, pure LF UTF-8 (`1,169` bytes) |
| Offending instructions | `Dockerfile` lines 21–22 (`RUN --mount=type=cache,target=/root/.cache/pip ...`) |
| Other `--mount` flags in `Dockerfile` | `0` |
| Multi-stage build, `COPY` paths, base images, `CMD`, `HEALTHCHECK` | All valid (`node:22-slim` -> `python:3.14-slim`, `uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}`) |
| `railway.json` JSON validity | Valid JSON (`builder: DOCKERFILE`, `dockerfilePath: Dockerfile`, `healthcheckPath: /api/v1/health`, `healthcheckTimeout: 120`) |

### Offending Lines (`Dockerfile`, commit `ec18f58`)

```dockerfile
COPY requirements-api.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --retries 10 --timeout 60 -r requirements-api.txt
```

---

## 3. Why Local Docker Passed While Railway Rejected It

- **Local Docker Desktop (BuildKit)** allows `RUN --mount=type=cache,target=/root/.cache/pip` without an explicit `id=...` argument; BuildKit implicitly derives the cache key from the `target` path.
- **Railway's Dockerfile validator** strictly requires an explicit `id=` parameter on BuildKit cache mounts (typically scoped to a service ID on multi-tenant build workers) to isolate caches across services.
- Because the `--mount=type=cache` line was added during an earlier local rebuild to work around a transient DNS download error, the local build succeeded and the incompatibility was only triggered when Railway parsed `Dockerfile`.

---

## 4. What Was NOT the Cause

- **Not** Windows CRLF line endings or UTF-8 BOM (pure LF, no BOM, 0 non-ASCII bytes).
- **Not** missing `COPY` source paths or invalid `.dockerignore` exclusions.
- **Not** `requirements-api.txt` package resolution (Linux wheels install cleanly).
- **Not** `railway.json` syntax or missing `PORT` binding.
