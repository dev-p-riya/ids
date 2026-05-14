from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import pandas as pd
import io
import json
from datetime import datetime
from services.inference import ids_model
from database import save_alert

router = APIRouter()


@router.post("/predict/csv")
async def predict_from_csv(file: UploadFile = File(...)):
    """
    Accepts a CSV file upload, runs the GNN model on it,
    returns predictions for every flow in the file.
    
    This is what the frontend calls when the user
    uploads a network capture file.
    """

    # Check file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported"
        )

    try:
        # Read uploaded file into memory
        contents = await file.read()
        df       = pd.read_csv(io.StringIO(contents.decode('utf-8')))

        # Limit to 1000 rows for speed
        # (full files can have millions of rows)
        if len(df) > 1000:
            df = df.head(1000)

        # Convert to list of dicts for inference
        flow_data = df.to_dict(orient='records')

        # Run GNN inference
        predictions = ids_model.predict(flow_data)

        # Count attacks
        attacks = [p for p in predictions if p['is_attack']]
        benign  = [p for p in predictions if not p['is_attack']]

        # Save alerts to database
        timestamp = datetime.now().isoformat()
        for attack in attacks:
            save_alert({
                "timestamp":  timestamp,
                "prediction": attack['prediction'],
                "confidence": attack['confidence'],
                "severity":   attack['severity'],
                "source":     file.filename
            })

        return JSONResponse({
            "status":        "success",
            "filename":      file.filename,
            "total_flows":   len(predictions),
            "attacks_found": len(attacks),
            "benign_found":  len(benign),
            "predictions":   predictions,
            "summary": {
                "attack_types": get_attack_summary(attacks),
                "high_severity": len([a for a in attacks if a['severity'] == 'high']),
                "med_severity":  len([a for a in attacks if a['severity'] == 'medium']),
                "low_severity":  len([a for a in attacks if a['severity'] == 'low']),
            }
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/flows")
async def predict_from_json(flows: list[dict]):
    """
    Accepts raw JSON flow data and returns predictions.
    Useful for programmatic access or live monitoring.
    """
    if not flows:
        raise HTTPException(status_code=400, detail="No flows provided")

    if len(flows) > 1000:
        flows = flows[:1000]

    try:
        predictions = ids_model.predict(flows)
        attacks     = [p for p in predictions if p['is_attack']]

        timestamp = datetime.now().isoformat()
        for attack in attacks:
            save_alert({
                "timestamp":  timestamp,
                "prediction": attack['prediction'],
                "confidence": attack['confidence'],
                "severity":   attack['severity'],
                "source":     "api"
            })

        return JSONResponse({
            "status":        "success",
            "total_flows":   len(predictions),
            "attacks_found": len(attacks),
            "predictions":   predictions
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_attack_summary(attacks: list) -> dict:
    """Count how many of each attack type were found."""
    summary = {}
    for a in attacks:
        t = a['prediction']
        summary[t] = summary.get(t, 0) + 1
    return summary