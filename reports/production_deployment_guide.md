# Production Deployment Guide (If Authorized)

1. Confirm written permission for hosting derived/aggregated Zippto metrics or DuckDB tables.
2. Run `pip-audit` and `npm audit --omit=dev` on a networked machine; fix HIGH/CRITICAL issues.
3. Build backend container (`docker build -t nightowl-api .`) — keep `data/processed/` mounted `:ro` externally, NEVER copied into image.
4. Build static frontend (`npm --prefix frontend ci && npm --prefix frontend run build`) and serve `frontend/dist/` behind Nginx/Caddy/Vercel with `/api/*` proxied to FastAPI.
5. Configure TLS/HTTPS, auth, rate limiting, and explicit production CORS origin env var.
6. Verify `/api/v1/health` returns `duckdb_read_only: true`.
