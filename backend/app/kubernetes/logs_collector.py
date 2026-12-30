from backend.app.kubernetes.kubectl import KubectlError, run_kubectl


TAIL_LINES = 100
MAX_LOG_CHARS = 12000


def _read_log(
    context_name: str,
    kubeconfig_path: str,
    namespace: str,
    pod_name: str,
    container_name: str,
    previous: bool = False,
) -> dict:
    args = [
        "--context", context_name,
        "logs", "-n", namespace, pod_name,
        "-c", container_name,
        f"--tail={TAIL_LINES}",
    ]
    if previous:
        args.append("--previous")

    try:
        content = run_kubectl(args, kubeconfig_path)
        truncated = len(content) > MAX_LOG_CHARS
        return {
            "available": True,
            "content": content[-MAX_LOG_CHARS:] if truncated else content,
            "truncated": truncated,
        }
    except KubectlError as exc:
        return {
            "available": False,
            "error": (exc.stderr or str(exc)).strip()[-2000:],
        }


def collect_pod_logs(
    context_name: str,
    kubeconfig_path: str,
    pods: list[dict],
) -> dict:
    results = []
    for pod in pods:
        namespace = pod.get("namespace")
        pod_name = pod.get("name")
        container_results = []

        for container in pod.get("containers", []):
            container_name = container.get("name")
            state = container.get("state")
            restart_count = container.get("restart_count", 0)
            entry = {
                "name": container_name,
                "state": state,
                "current": None,
                "previous": None,
                "note": None,
            }

            if state in ("running", "terminated"):
                entry["current"] = _read_log(
                    context_name, kubeconfig_path, namespace, pod_name, container_name
                )
            elif restart_count > 0:
                entry["note"] = "Container is currently waiting; previous-instance logs are requested."
            else:
                entry["note"] = "Container has not started; container logs are not available yet."

            if restart_count > 0:
                entry["previous"] = _read_log(
                    context_name, kubeconfig_path, namespace, pod_name, container_name,
                    previous=True,
                )
            container_results.append(entry)

        results.append({
            "pod": pod_name,
            "namespace": namespace,
            "containers": container_results,
        })

    return {
        "status": "success",
        "tail_lines_per_container": TAIL_LINES,
        "pods": results,
    }
