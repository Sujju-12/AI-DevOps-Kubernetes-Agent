from fastapi.testclient import TestClient

from backend.app.api import routes
from backend.app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_investigate_collects_evidence_and_returns_diagnosis(monkeypatch):
    evidence = {
        "pods": {"total_pods": 1, "pods": []},
        "events": {"total_events": 0, "events": []},
        "logs": {"pods": []},
        "rule_based_findings": {"unhealthy_pod_count": 0, "items": []},
    }
    diagnosis = {
        "root_cause": "No unhealthy pods were observed.",
        "explanation": "The collected pod evidence reports no unhealthy pods.",
        "evidence": ["unhealthy_pods=0"],
        "recommended_fix": "No corrective action indicated by the collected evidence.",
        "suggested_commands": ["kubectl get pods -n demo"],
        "confidence": 90,
        "limitations": [],
    }
    received = {}

    def fake_collect(context_name, kubeconfig_path, namespace):
        received["target"] = (context_name, namespace)
        return evidence

    async def fake_diagnose(collected):
        received["evidence"] = collected
        return diagnosis

    monkeypatch.setattr(routes, "collect_evidence", fake_collect)
    monkeypatch.setattr(routes, "diagnose", fake_diagnose)

    response = client.post(
        "/investigate",
        json={"context_name": "kind-demo", "namespace": "demo"},
    )

    assert response.status_code == 200
    assert received["target"] == ("kind-demo", "demo")
    assert received["evidence"] is evidence
    assert response.json()["evidence"]["events"]["total_events"] == 0
    assert response.json()["diagnosis"]["confidence"] == 90
