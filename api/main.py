"""NightOwl Intelligence — Read-Only FastAPI Analytics Server.

Serves validated DuckDB analytical tables, official 12 answers, experiment
statistics, and the deterministic profitability simulator to the React frontend.

Run from repository root:
    .\\.venv\\Scripts\\uvicorn.exe api.main:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers.endpoints import router as api_router


app = FastAPI(
    title="NightOwl Intelligence API",
    description="Read-only financial & experimentation analytics API backed by DuckDB and validated Python pipelines.",
    version="1.0.0",
)

# Narrow local development CORS (Vite proxy handles /api in dev as well)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(api_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "NightOwl Intelligence API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
