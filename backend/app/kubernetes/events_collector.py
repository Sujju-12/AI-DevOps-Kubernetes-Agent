import json

from backend.app.kubernetes.kubectl import run_kubectl


def collect_events(
    context_name: str,
    kubeconfig_path: str = "",
    namespace: str | None = None,
    limit: int = 200,
) -> dict:
    if not context_name.strip():
        raise ValueError("context_name is required")

    args = ["--context", context_name, "get", "events"]
    args.extend(["-n", namespace] if namespace else ["-A"])
    args.extend(["-o", "json"])
    payload = json.loads(run_kubectl(args, kubeconfig_path))

    events = []
    for item in payload.get("items", []):
        metadata = item.get("metadata", {})
        involved = item.get("involvedObject", {})
        source = item.get("reportingController") or item.get("source", {}).get("component")
        timestamp = (
            item.get("eventTime")
            or item.get("lastTimestamp")
            or item.get("series", {}).get("lastObservedTime")
            or metadata.get("creationTimestamp")
        )
        events.append({
            "namespace": metadata.get("namespace", involved.get("namespace")),
            "name": metadata.get("name"),
            "type": item.get("type", "Normal"),
            "reason": item.get("reason"),
            "message": item.get("message", ""),
            "count": item.get("count") or item.get("series", {}).get("count", 1),
            "involved_object": {
                "kind": involved.get("kind"),
                "name": involved.get("name"),
                "namespace": involved.get("namespace") or metadata.get("namespace"),
            },
            "source": source,
            "last_observed": timestamp,
        })

    events.sort(key=lambda event: event.get("last_observed") or "", reverse=True)
    events = events[:max(1, limit)]
    return {
        "status": "success",
        "namespace_filter": namespace,
        "total_events": len(events),
        "warning_events": sum(1 for event in events if event["type"] == "Warning"),
        "events": events,
    }
