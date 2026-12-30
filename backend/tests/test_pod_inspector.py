import json

from backend.app.kubernetes import pod_inspector


def test_inspect_pods_classifies_image_pull(monkeypatch):
    payload = {
        "items": [{
            "metadata": {"name": "web", "namespace": "demo"},
            "spec": {"containers": [{"name": "web"}]},
            "status": {
                "phase": "Pending",
                "containerStatuses": [{
                    "ready": False,
                    "restartCount": 0,
                    "state": {"waiting": {"reason": "ImagePullBackOff"}},
                }],
            },
        }]
    }
    monkeypatch.setattr(pod_inspector, "run_kubectl", lambda *a, **k: json.dumps(payload))
    result = pod_inspector.inspect_pods("kind-demo")
    assert result["total_pods"] == 1
    assert result["pods"][0]["status"] == "ImagePullBackOff"
    assert result["unhealthy_pods"] == 1


def test_inspect_pods_classifies_running_not_ready(monkeypatch):
    payload = {
        "items": [{
            "metadata": {"name": "api", "namespace": "demo"},
            "spec": {"containers": [{"name": "api"}]},
            "status": {
                "phase": "Running",
                "containerStatuses": [{
                    "ready": False,
                    "restartCount": 2,
                    "state": {"running": {}},
                }],
            },
        }]
    }
    monkeypatch.setattr(pod_inspector, "run_kubectl", lambda *a, **k: json.dumps(payload))
    result = pod_inspector.inspect_pods("kind-demo")
    assert result["pods"][0]["status"] == "NotReady"
    assert result["pods"][0]["restart_count"] == 2
