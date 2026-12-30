import json

from backend.app.kubernetes import pod_inspector


def test_inspect_pods_classifies_image_pull_and_keeps_container_details(monkeypatch):
    payload = {
        "items": [{
            "metadata": {
                "name": "web",
                "namespace": "demo",
                "creationTimestamp": "2026-12-30T10:00:00Z",
            },
            "spec": {
                "nodeName": "kind-worker",
                "containers": [{"name": "web", "image": "nginx:bad-tag"}],
            },
            "status": {
                "phase": "Pending",
                "podIP": None,
                "containerStatuses": [{
                    "name": "web",
                    "ready": False,
                    "restartCount": 0,
                    "state": {
                        "waiting": {
                            "reason": "ImagePullBackOff",
                            "message": "Back-off pulling image nginx:bad-tag",
                        }
                    },
                }],
                "conditions": [{
                    "type": "PodScheduled",
                    "status": "True",
                    "lastTransitionTime": "2026-12-30T10:00:00Z",
                }],
            },
        }]
    }
    monkeypatch.setattr(pod_inspector, "run_kubectl", lambda *a, **k: json.dumps(payload))

    result = pod_inspector.inspect_pods("kind-demo", namespace="demo")

    assert result["total_pods"] == 1
    pod = result["pods"][0]
    assert pod["status"] == "ImagePullBackOff"
    assert pod["containers"][0]["image"] == "nginx:bad-tag"
    assert pod["containers"][0]["reason"] == "ImagePullBackOff"
    assert pod["containers"][0]["message"] == "Back-off pulling image nginx:bad-tag"
    assert pod["node_name"] == "kind-worker"
    assert pod["conditions"][0]["type"] == "PodScheduled"
    assert result["unhealthy_pods"] == 1


def test_inspect_pods_classifies_running_not_ready(monkeypatch):
    payload = {
        "items": [{
            "metadata": {"name": "api", "namespace": "demo"},
            "spec": {"containers": [{"name": "api", "image": "api:latest"}]},
            "status": {
                "phase": "Running",
                "containerStatuses": [{
                    "name": "api",
                    "ready": False,
                    "restartCount": 2,
                    "state": {"running": {}},
                    "lastState": {"terminated": {"reason": "Error", "exitCode": 1}},
                }],
            },
        }]
    }
    monkeypatch.setattr(pod_inspector, "run_kubectl", lambda *a, **k: json.dumps(payload))

    result = pod_inspector.inspect_pods("kind-demo")

    assert result["pods"][0]["status"] == "NotReady"
    assert result["pods"][0]["restart_count"] == 2
    assert result["pods"][0]["containers"][0]["last_termination_reason"] == "Error"
