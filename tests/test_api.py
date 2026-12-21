"""API tests with the GNN mocked out — no GPU/dataset/model needed."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pandas")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

import database  # noqa: E402
import main  # noqa: E402
from services.inference import ids_model  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    # Keep alert writes out of the repo during tests.
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "alerts.json"))
    return TestClient(main.app)


def test_root_and_health(client):
    assert client.get("/").status_code == 200
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert "model_ready" in health.json()


def test_alerts_empty_then_summary(client):
    assert client.get("/api/alerts").json()["count"] == 0
    summary = client.get("/api/alerts/summary").json()
    assert summary["total_alerts"] == 0


def test_predict_flows_with_mocked_model(client, monkeypatch):
    def fake_predict(flow_data):
        return [{
            "flow_index": i,
            "prediction": "PortScan",
            "confidence": 0.9,
            "is_attack": True,
            "severity": "low",
        } for i, _ in enumerate(flow_data)]

    monkeypatch.setattr(ids_model, "predict", fake_predict)
    res = client.post("/api/predict/flows", json=[{"a": 1}, {"a": 2}])
    assert res.status_code == 200
    body = res.json()
    assert body["total_flows"] == 2
    assert body["attacks_found"] == 2
    # Attacks were persisted as alerts.
    assert client.get("/api/alerts").json()["count"] == 2


def test_predict_flows_rejects_empty(client):
    assert client.post("/api/predict/flows", json=[]).status_code == 400


def test_predict_csv_rejects_non_csv(client):
    res = client.post(
        "/api/predict/csv",
        files={"file": ("flows.txt", b"a,b\n1,2\n", "text/plain")},
    )
    assert res.status_code == 400


def test_predict_returns_503_when_model_missing(client, monkeypatch):
    def no_model(flow_data):
        raise RuntimeError("Model artifacts not found")

    monkeypatch.setattr(ids_model, "predict", no_model)
    res = client.post("/api/predict/flows", json=[{"a": 1}])
    assert res.status_code == 503
