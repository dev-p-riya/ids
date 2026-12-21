"""Prediction endpoints: CSV upload and raw JSON flows."""

import io
import logging
from datetime import datetime, timezone

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from database import save_alert
from services.inference import ids_model

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_FLOWS = 1000


def get_attack_summary(attacks: list) -> dict:
    """Count how many of each attack type were found."""
    summary = {}
    for a in attacks:
        t = a["prediction"]
        summary[t] = summary.get(t, 0) + 1
    return summary


def _run_prediction(flow_data: list[dict], source: str) -> list[dict]:
    """Run inference and persist attack alerts; maps errors to HTTP."""
    try:
        predictions = ids_model.predict(flow_data)
    except RuntimeError as exc:  # model artifacts missing/unloaded
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception:
        logger.exception("Prediction failed")
        raise HTTPException(
            status_code=500, detail="Prediction failed"
        ) from None

    timestamp = datetime.now(timezone.utc).isoformat()
    for attack in (p for p in predictions if p["is_attack"]):
        save_alert({
            "timestamp": timestamp,
            "prediction": attack["prediction"],
            "confidence": attack["confidence"],
            "severity": attack["severity"],
            "source": source,
        })
    return predictions


@router.post("/predict/csv")
async def predict_from_csv(file: UploadFile = File(...)):
    """Accept a network-flow CSV upload and classify every flow."""
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400, detail="Only CSV files are supported"
        )

    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB)",
        )
    try:
        df = pd.read_csv(io.StringIO(contents.decode("utf-8")))
    except (UnicodeDecodeError, pd.errors.ParserError,
            pd.errors.EmptyDataError):
        raise HTTPException(
            status_code=400, detail="Could not parse CSV file"
        ) from None
    if df.empty:
        raise HTTPException(status_code=400, detail="CSV file has no rows")

    predictions = _run_prediction(
        df.head(MAX_FLOWS).to_dict(orient="records"), filename
    )
    attacks = [p for p in predictions if p["is_attack"]]
    return JSONResponse({
        "status": "success",
        "filename": filename,
        "total_flows": len(predictions),
        "attacks_found": len(attacks),
        "benign_found": len(predictions) - len(attacks),
        "predictions": predictions,
        "summary": {
            "attack_types": get_attack_summary(attacks),
            "high_severity": sum(a["severity"] == "high" for a in attacks),
            "med_severity": sum(a["severity"] == "medium" for a in attacks),
            "low_severity": sum(a["severity"] == "low" for a in attacks),
        },
    })


@router.post("/predict/flows")
async def predict_from_json(flows: list[dict]):
    """Accept raw JSON flow records and return predictions."""
    if not flows:
        raise HTTPException(status_code=400, detail="No flows provided")
    predictions = _run_prediction(flows[:MAX_FLOWS], "api")
    attacks = [p for p in predictions if p["is_attack"]]
    return JSONResponse({
        "status": "success",
        "total_flows": len(predictions),
        "attacks_found": len(attacks),
        "predictions": predictions,
    })
