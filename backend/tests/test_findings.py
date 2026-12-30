from backend.app.kubernetes.findings import build_findings


def test_findings_join_pod_state_with_matching_event_and_logs():
    evidence = {
        "pods": {
            "pods": [{
                "name": "nginx-demo-abc",
                "namespace": "demo",
                "phase": "Pending",
                "status": "ImagePullBackOff",
                "ready": "0/1",
                "healthy": False,
                "issues": ["ImagePullBackOff", "Pending"],
                "containers": [{
                    "name": "nginx",
                    "state": "waiting",
                    "reason": "ImagePullBackOff",
                    "message": "Back-off pulling image",
                    "restart_count": 0,
                }],
            }]
        },
        "events": {
            "events": [{
                "type": "Warning",
                "reason": "Failed",
                "message": 'Failed to pull image "nginx:bad-tag"',
                "involved_object": {
                    "kind": "Pod",
                    "name": "nginx-demo-abc",
                    "namespace": "demo",
                },
            }]
        },
        "logs": {"pods": []},
    }

    findings = build_findings(evidence)

    item = findings["items"][0]
    assert findings["unhealthy_pod_count"] == 1
    assert any("ImagePullBackOff" in value for value in item["observations"])
    assert any("nginx:bad-tag" in value for value in item["observations"])
