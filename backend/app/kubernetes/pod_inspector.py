import json

from backend.app.kubernetes.kubectl import run_kubectl


def _container_issues(status: dict) -> list[str]:
    issues: list[str] = []
    for key in ("initContainerStatuses", "containerStatuses", "ephemeralContainerStatuses"):
        for container in status.get(key, []):
            state = container.get("state", {})
            waiting = state.get("waiting", {})
            terminated = state.get("terminated", {})
            previous = container.get("lastState", {}).get("terminated", {})
            for reason in (waiting.get("reason"), terminated.get("reason"), previous.get("reason")):
                if reason and reason != "Completed" and reason not in issues:
                    issues.append(reason)
    return issues


def inspect_pods(context_name: str, kubeconfig_path: str = "", namespace: str | None = None) -> dict:
    if not context_name.strip():
        raise ValueError("context_name is required")

    args = ["--context", context_name, "get", "pods"]
    if namespace:
        args.extend(["-n", namespace])
    else:
        args.append("-A")
    args.extend(["-o", "json"])

    payload = json.loads(run_kubectl(args, kubeconfig_path))
    results = []

    for pod in payload.get("items", []):
        metadata = pod.get("metadata", {})
        spec = pod.get("spec", {})
        status = pod.get("status", {})
        phase = status.get("phase", "Unknown")
        containers = status.get("containerStatuses", [])
        desired = len(spec.get("containers", []))
        ready_count = sum(1 for item in containers if item.get("ready"))
        issues = _container_issues(status)

        if phase in ("Pending", "Failed", "Unknown"):
            issues.append(phase)
        if phase == "Running" and ready_count < desired:
            issues.append("NotReady")

        healthy = (
            phase == "Succeeded" and not issues
        ) or (
            phase == "Running" and desired > 0 and ready_count == desired and not issues
        )

        primary = issues[0] if issues else ("Completed" if phase == "Succeeded" else phase)
        results.append({
            "name": metadata.get("name", "unknown"),
            "namespace": metadata.get("namespace", "default"),
            "phase": phase,
            "status": primary,
            "ready": f"{ready_count}/{desired}",
            "restart_count": sum(item.get("restartCount", 0) for key in ("initContainerStatuses", "containerStatuses", "ephemeralContainerStatuses") for item in status.get(key, [])),
            "healthy": healthy,
            "issues": list(dict.fromkeys(issues)),
        })

    healthy_count = sum(1 for item in results if item["healthy"])
    return {
        "status": "success",
        "cluster": context_name,
        "namespace_filter": namespace,
        "total_pods": len(results),
        "healthy_pods": healthy_count,
        "unhealthy_pods": len(results) - healthy_count,
        "pods": results,
    }
