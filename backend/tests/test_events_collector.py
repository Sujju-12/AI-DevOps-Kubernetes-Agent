import json

from backend.app.kubernetes import events_collector


def test_collect_events_returns_pod_reason_and_message(monkeypatch):
    payload = {
        "items": [{
            "metadata": {
                "name": "nginx-pull-failed.123",
                "namespace": "ai-kubernetes-agent",
                "creationTimestamp": "2026-12-30T10:00:00Z",
            },
            "involvedObject": {
                "kind": "Pod",
                "name": "nginx-demo-abc",
                "namespace": "ai-kubernetes-agent",
            },
            "type": "Warning",
            "reason": "Failed",
            "message": 'Failed to pull image "nginx:bad-tag"',
            "count": 3,
            "source": {"component": "kubelet"},
        }]
    }
    monkeypatch.setattr(events_collector, "run_kubectl", lambda *a, **k: json.dumps(payload))

    result = events_collector.collect_events(
        "kind-demo", namespace="ai-kubernetes-agent"
    )

    assert result["total_events"] == 1
    assert result["warning_events"] == 1
    event = result["events"][0]
    assert event["reason"] == "Failed"
    assert event["involved_object"]["name"] == "nginx-demo-abc"
    assert "nginx:bad-tag" in event["message"]
