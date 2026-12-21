"""FastAPI entry point for the GNN intrusion detection API.

Run from the backend/ directory:
    uvicorn main:app --host 127.0.0.1 --port 8000
Add --reload only for local development.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.alerts import router as alerts_router
from routes.predict import router as predict_router
from services.inference import ids_model

app = FastAPI(
    title="IDS — Intrusion Detection System",
    description="GNN-based network intrusion detection API",
    version="1.0.0",
)

# Only the local React dev server by default. Override with a
# comma-separated CORS_ORIGINS env var, e.g.
# CORS_ORIGINS=https://example.com,http://localhost:5173
_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(predict_router, prefix="/api", tags=["Prediction"])
app.include_router(alerts_router, prefix="/api", tags=["Alerts"])


@app.get("/")
def root():
    return {"message": "IDS API is running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "healthy", "model_ready": ids_model.is_ready}
