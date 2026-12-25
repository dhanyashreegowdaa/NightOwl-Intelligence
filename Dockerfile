# NightOwl Intelligence - Single-Origin Production Container (React SPA + FastAPI)
# NEVER embed data/raw/ or .env secrets inside publicly distributed images.
# Mount validated processed warehouse read-only at runtime: -v ./data/processed:/app/data/processed:ro

FROM node:22-slim AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    RESEARCH_PROVIDER=local \
    PORT=8000

COPY requirements-api.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --retries 10 --timeout 60 -r requirements-api.txt

COPY api ./api
COPY src ./src
COPY sql ./sql
COPY reports ./reports
COPY --from=frontend-build /build/frontend/dist ./frontend/dist

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; p = os.getenv('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{p}/api/v1/health')" || exit 1

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
