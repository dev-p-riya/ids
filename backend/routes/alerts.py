from fastapi import APIRouter
from fastapi.responses import JSONResponse
from database import get_alerts, clear_alerts

router = APIRouter()


@router.get("/alerts")
async def get_all_alerts():
    alerts = get_alerts()
    return JSONResponse({
        "status": "success",
        "count":  len(alerts),
        "alerts": alerts
    })


@router.get("/alerts/summary")
async def get_alert_summary():
    alerts = get_alerts()

    by_type = {}
    for alert in alerts:
        t = alert.get('prediction', 'Unknown')
        by_type[t] = by_type.get(t, 0) + 1

    by_severity = {"high": 0, "medium": 0, "low": 0, "none": 0}
    for alert in alerts:
        s = alert.get('severity', 'none')
        by_severity[s] = by_severity.get(s, 0) + 1

    return JSONResponse({
        "status":       "success",
        "total_alerts": len(alerts),
        "by_type":      by_type,
        "by_severity":  by_severity
    })


@router.delete("/alerts")
async def delete_all_alerts():
    clear_alerts()
    return JSONResponse({"status": "success", "message": "All alerts cleared"})