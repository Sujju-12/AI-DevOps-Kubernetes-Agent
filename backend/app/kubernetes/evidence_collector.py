from backend.app.kubernetes.events_collector import collect_events
from backend.app.kubernetes.findings import build_findings
from backend.app.kubernetes.logs_collector import collect_pod_logs
from backend.app.kubernetes.pod_inspector import inspect_pods


def collect_evidence(
    context_name: str,
    kubeconfig_path: str = "",
    namespace: str | None = None,
) -> dict:
    pods = inspect_pods(context_name, kubeconfig_path, namespace)
    events = collect_events(context_name, kubeconfig_path, namespace)
    logs = collect_pod_logs(context_name, kubeconfig_path, pods.get("pods", []))

    evidence = {
        "pods": pods,
        "events": events,
        "logs": logs,
    }
    evidence["rule_based_findings"] = build_findings(evidence)
    return evidence
