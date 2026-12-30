from backend.app.kubernetes import logs_collector
from backend.app.kubernetes.kubectl import KubectlError


def test_waiting_container_without_restarts_does_not_request_logs(monkeypatch):
    calls = []
    monkeypatch.setattr(
        logs_collector,
        "run_kubectl",
        lambda *args, **kwargs: calls.append(args) or "",
    )
    result = logs_collector.collect_pod_logs(
        "kind-demo",
        "",
        [{
            "name": "web",
            "namespace": "demo",
            "containers": [{
                "name": "web",
                "state": "waiting",
                "restart_count": 0,
            }],
        }],
    )

    assert calls == []
    assert result["pods"][0]["containers"][0]["current"] is None
    assert "not started" in result["pods"][0]["containers"][0]["note"]


def test_running_container_logs_are_collected(monkeypatch):
    calls = []

    def fake_run(args, kubeconfig_path):
        calls.append(args)
        return "nginx started"

    monkeypatch.setattr(logs_collector, "run_kubectl", fake_run)
    result = logs_collector.collect_pod_logs(
        "kind-demo",
        "",
        [{
            "name": "web",
            "namespace": "demo",
            "containers": [{
                "name": "web",
                "state": "running",
                "restart_count": 0,
            }],
        }],
    )

    assert len(calls) == 1
    assert "logs" in calls[0]
    assert result["pods"][0]["containers"][0]["current"]["content"] == "nginx started"


def test_previous_logs_are_collected_for_restarting_container(monkeypatch):
    calls = []

    def fake_run(args, kubeconfig_path):
        calls.append(args)
        if "--previous" in args:
            return "previous crash output"
        raise KubectlError("container not running", "container waiting")

    monkeypatch.setattr(logs_collector, "run_kubectl", fake_run)
    result = logs_collector.collect_pod_logs(
        "kind-demo",
        "",
        [{
            "name": "api",
            "namespace": "demo",
            "containers": [{
                "name": "api",
                "state": "waiting",
                "restart_count": 2,
            }],
        }],
    )

    assert len(calls) == 1
    assert "--previous" in calls[0]
    assert result["pods"][0]["containers"][0]["previous"]["content"] == "previous crash output"
