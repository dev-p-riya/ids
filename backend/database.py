import json
import os

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "alerts_db.json"
)


def _load() -> list:
    if not os.path.exists(DB_PATH):
        return []
    with open(DB_PATH, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save(alerts: list):
    with open(DB_PATH, "w") as f:
        json.dump(alerts, f, indent=2)


def save_alert(alert: dict):
    alerts = _load()
    alert['id'] = len(alerts) + 1
    alerts.append(alert)
    if len(alerts) > 1000:
        alerts = alerts[-1000:]
    _save(alerts)
    print(f"Alert saved: {alert['prediction']} ({alert['severity']})")


def get_alerts() -> list:
    alerts = _load()
    return list(reversed(alerts))


def clear_alerts():
    _save([])