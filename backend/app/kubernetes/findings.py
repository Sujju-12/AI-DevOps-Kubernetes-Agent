def build_findings(evidence: dict) -> dict:
    pod_items = evidence.get("pods", {}).get("pods", [])
    event_items = evidence.get("events", {}).get("events", [])
    logs_by_pod = {
        (item.get("namespace"), item.get("pod")): item
        for item in evidence.get("logs", {}).get("pods", [])
    }

    findings = []
    for pod in pod_items:
        if pod.get("healthy"):
            continue

        pod_name = pod.get("name")
        namespace = pod.get("namespace")
        observations = [
            f"Pod phase is {pod.get('phase', 'Unknown')}.",
            f"Pod readiness is {pod.get('ready', 'unknown')}.",
        ]

        for container in pod.get("containers", []):
            name = container.get("name", "unknown")
            state = container.get("state", "unknown")
            reason = container.get("reason")
            message = container.get("message")
            observations.append(
                f"Container {name}: state={state}, reason={reason or 'not reported'}, "
                f"restart_count={container.get('restart_count', 0)}."
            )
            if message:
                observations.append(f"Container {name} status message: {message}")
            if container.get("last_termination_reason"):
                observations.append(
                    f"Container {name} previous termination reason: "
                    f"{container['last_termination_reason']} "
                    f"(exit code {container.get('last_exit_code')})."
                )

        related_events = [
            event for event in event_items
            if event.get("involved_object", {}).get("kind") == "Pod"
            and event.get("involved_object", {}).get("name") == pod_name
            and event.get("involved_object", {}).get("namespace") == namespace
        ]
        for event in related_events:
            observations.append(
                f"Kubernetes event {event.get('type')} {event.get('reason')}: "
                f"{event.get('message')}"
            )

        log_result = logs_by_pod.get((namespace, pod_name), {})
        for container_logs in log_result.get("containers", []):
            for log_type in ("current", "previous"):
                log_entry = container_logs.get(log_type)
                if log_entry and log_entry.get("available") and log_entry.get("content"):
                    observations.append(
                        f"{log_type.title()} logs for {container_logs.get('name')}: "
                        f"{log_entry['content']}"
                    )

        if not related_events:
            observations.append("No events directly associated with this pod were returned.")
        if not log_result:
            observations.append("No container log records were collected for this pod.")

        findings.append({
            "pod": pod_name,
            "namespace": namespace,
            "reported_status": pod.get("status"),
            "issues": pod.get("issues", []),
            "observations": observations,
        })

    return {
        "unhealthy_pod_count": len(findings),
        "items": findings,
        "note": "Findings are deterministic summaries of collected Kubernetes data; they are not model-generated conclusions.",
    }
