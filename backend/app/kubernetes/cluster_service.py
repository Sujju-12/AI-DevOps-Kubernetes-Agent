from backend.app.kubernetes.kubectl import run_kubectl


def discover_contexts(kubeconfig_path: str = "") -> dict:
    names = run_kubectl(["config", "get-contexts", "-o", "name"], kubeconfig_path)
    current = run_kubectl(["config", "view", "-o", "jsonpath={.current-context}"], kubeconfig_path).strip()
    contexts = [name.strip() for name in names.splitlines() if name.strip()]
    return {
        "status": "success",
        "current_context": current or None,
        "clusters": [{"name": name, "current": name == current} for name in contexts],
    }


def validate_context(context_name: str, kubeconfig_path: str = "") -> dict:
    contexts = discover_contexts(kubeconfig_path)["clusters"]
    if context_name not in {item["name"] for item in contexts}:
        raise ValueError("Unknown Kubernetes context.")
    raw = run_kubectl(
        ["--context", context_name, "get", "--raw=/version"],
        kubeconfig_path,
    )
    import json
    version = json.loads(raw)
    return {
        "context_name": context_name,
        "status": "reachable",
        "server_version": version.get("gitVersion"),
        "message": "Kubernetes API server responded successfully.",
    }
