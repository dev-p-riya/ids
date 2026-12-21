"""Tiny JSON-file alert store (demo scale, capped at 1000 alerts).

Not suitable for production/concurrent use — swap for a real
database (e.g. SQLite/PostgreSQL) before deploying anywhere shared.
"""

import json
import os
import tempfile

DB_PATH = os.environ.get(
    "IDS_ALERTS_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "alerts_db.json"),
)
MAX_ALERTS = 1000


def _load() -> list:
    if not os.path.exists(DB_PATH):
        return []
    try:
        with open(DB_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save(alerts: list):
    # Write to a temp file then replace, so a crash mid-write does
    # not corrupt the existing alerts file.
    directory = os.path.dirname(os.path.abspath(DB_PATH))
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(alerts, f, indent=2)
        os.replace(tmp_path, DB_PATH)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def save_alert(alert: dict):
    alerts = _load()
    # max+1 (not len+1) so IDs stay unique after old alerts are trimmed.
    alert["id"] = max((a.get("id", 0) for a in alerts), default=0) + 1
    alerts.append(alert)
    if len(alerts) > MAX_ALERTS:
        alerts = alerts[-MAX_ALERTS:]
    _save(alerts)


def get_alerts() -> list:
    return list(reversed(_load()))


def clear_alerts():
    _save([])
