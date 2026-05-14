from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.predict import router as predict_router
from routes.alerts  import router as alerts_router

app = FastAPI(
    title="IDS — Intrusion Detection System",
    description="GNN-based network intrusion detection API",
    version="1.0.0"
)

# CORS middleware — this is what allows the React frontend
# (running on port 5173) to talk to this backend (port 8000)
# Without this, the browser blocks all requests between
# different ports as a security measure
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(predict_router, prefix="/api", tags=["Prediction"])
app.include_router(alerts_router,  prefix="/api", tags=["Alerts"])


@app.get("/")
def root():
    return {
        "message": "IDS API is running",
        "docs":    "http://localhost:8000/docs"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}