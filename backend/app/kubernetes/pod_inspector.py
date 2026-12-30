import json

from backend.app.kubernetes.kubectl import run_kubectl


_STATUS_KEYS = (
    ("initContainers", "initContainerStatuses", "init"),
    ("containers", "containerStatuses", "regular"),
    ("ephemeralContainers", "ephemeralContainerStatuses", "ephemeral"),
)


def _container_details(spec: dict, status: dict) -> list[dict]:
    details = []
    for spec_key, status_key, container_type in _STATUS_KEYS:
        specs = {item.get("name"): item for item in spec.get(spec_key, [])}
        statuses = {item.get("name"): item for item in status.get(status_key, [])}
        for name in dict.fromkeys([*specs.keys(), *statuses.keys()]):
            container_spec = specs.get(name, {})
            container_status = statuses.get(name, {})
            state = container_status.get("state", {})
            waiting = state.get("waiting", {})
            running = state.get("running", {})
            terminated = state.get("terminated", {})
            previous = container_status.get("lastState", {}).get("terminated", {})

            if waiting:
                state_name = "waiting"
                reason = waiting.get("reason")
                message = waiting.get("message")
            elif running:
                state_name = "running"
                reason = None
                message = None
            elif terminated:
                state_name = "terminated"
                reason = terminated.get("reason")
                message = terminated.get("message")
            else:
                state_name = "not_started"
                reason = None
                message = None

            details.append({
                "name": name or "unknown",
                "type": container_type,
                "image": container_spec.get("image"),
                "state": state_name,
                "reason": reason,
                "message": message,
                "ready": bool(container_status.get("ready", False)),
                "restart_count": container_status.get("restartCount", 0),
                "last_termination_reason": previous.get("reason"),
                "last_termination_message": previous.get("message"),
                "last_exit_code": previous.get("exitCode"),
                "current_exit_code": terminated.get("exitCode"),
            })
    return details


def _issues(status: dict) -> list[str]:
    found = []
    for key in ("initContainerStatuses", "containerStatuses", "ephemeralContainerStatuses"):
        for container in status.get(key, []):
            state = container.get("state", {})
            previous = container.get("lastState", {}).get("terminated", {})
            for reason in (
                state.get("waiting", {}).get("reason"),
                state.get("terminated", {}).get("reason"),
                previous.get("reason"),
            ):
                if reason and reason != "Completed" and reason not in found:
                    found.append(reason)
    return found


def inspect_pods(
    context_name: str,
    kubeconfig_path: str = "",
    namespace: str | None = None,
) -> dict:
    if not context_name.strip():
        raise ValueError("context_name is required")

    args = ["--context", context_name, "get", "pods"]
    args.extend(["-n", namespace] if namespace else ["-A"])
    args.extend(["-o", "json"])
    payload = json.loads(run_kubectl(args, kubeconfig_path))

    items = []
    for pod in payload.get("items", []):
        meta = pod.get("metadata", {})
        spec = pod.get("spec", {})
        status = pod.get("status", {})
        phase = status.get("phase", "Unknown")
        container_details = _container_details(spec, status)
        desired = len(spec.get("containers", []))
        regular_statuses = status.get("containerStatuses", [])
        ready = sum(1 for container in regular_statuses if container.get("ready"))
        issues = _issues(status)

        if phase in ("Pending", "Failed", "Unknown"):
            issues.append(phase)
        if phase == "Running" and ready < desired:
            issues.append("NotReady")
        issues = list(dict.fromkeys(issues))

        restart_count = sum(
            container.get("restartCount", 0)
            for key in ("initContainerStatuses", "containerStatuses", "ephemeralContainerStatuses")
            for container in status.get(key, [])
        )
        healthy = (
            (phase == "Succeeded" and not issues)
            or (phase == "Running" and desired > 0 and ready == desired and not issues)
        )

        conditions = [
            {
                "type": condition.get("type"),
                "status": condition.get("status"),
                "reason": condition.get("reason"),
                "message": condition.get("message"),
                "last_transition_time": condition.get("lastTransitionTime"),
            }
            for condition in status.get("conditions", [])
        ]

        items.append({
            "name": meta.get("name", "unknown"),
            "namespace": meta.get("namespace", "default"),
            "phase": phase,
            "status": issues[0] if issues else ("Completed" if phase == "Succeeded" else phase),
            "pod_reason": status.get("reason"),
            "pod_message": status.get("message"),
            "ready": f"{ready}/{desired}",
            "restart_count": restart_count,
            "healthy": healthy,
            "issues": issues,
            "node_name": spec.get("nodeName"),
            "pod_ip": status.get("podIP"),
            "created_at": meta.get("creationTimestamp"),
            "owner_references": [
                {"kind": owner.get("kind"), "name": owner.get("name")}
                for owner in meta.get("ownerReferences", [])
            ],
            "conditions": conditions,
            "containers": container_details,
        })

    healthy_count = sum(1 for item in items if item["healthy"])
    return {
        "status": "success",
        "cluster": context_name,
        "namespace_filter": namespace,
        "total_pods": len(items),
        "healthy_pods": healthy_count,
        "unhealthy_pods": len(items) - healthy_count,
        "pods": items,
    }
