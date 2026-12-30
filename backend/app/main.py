from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import dashboard, files, fusion, validation

app = FastAPI(title="CIO FUSION – YAMOUSSOUKRO", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(files.router)
app.include_router(validation.router)
app.include_router(fusion.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "application": "CIO FUSION – YAMOUSSOUKRO"}


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
