import json
from backend.app.kubernetes.kubectl import run_kubectl

def _issues(status: dict) -> list[str]:
    found = []
    for key in ('initContainerStatuses', 'containerStatuses', 'ephemeralContainerStatuses'):
        for container in status.get(key, []):
            state = container.get('state', {})
            previous = container.get('lastState', {}).get('terminated', {})
            for reason in (state.get('waiting', {}).get('reason'), state.get('terminated', {}).get('reason'), previous.get('reason')):
                if reason and reason != 'Completed' and reason not in found:
                    found.append(reason)
    return found

def inspect_pods(context_name: str, kubeconfig_path: str = '', namespace: str | None = None) -> dict:
    if not context_name.strip():
        raise ValueError('context_name is required')
    args = ['--context', context_name, 'get', 'pods']
    args.extend(['-n', namespace] if namespace else ['-A'])
    args.extend(['-o', 'json'])
    payload = json.loads(run_kubectl(args, kubeconfig_path))
    items = []
    for pod in payload.get('items', []):
        meta, spec, status = pod.get('metadata', {}), pod.get('spec', {}), pod.get('status', {})
        phase = status.get('phase', 'Unknown')
        containers = status.get('containerStatuses', [])
        desired = len(spec.get('containers', []))
        ready = sum(1 for c in containers if c.get('ready'))
        issues = _issues(status)
        if phase in ('Pending', 'Failed', 'Unknown'):
            issues.append(phase)
        if phase == 'Running' and ready < desired:
            issues.append('NotReady')
        issues = list(dict.fromkeys(issues))
        healthy = (phase == 'Succeeded' and not issues) or (phase == 'Running' and desired > 0 and ready == desired and not issues)
        items.append({'name': meta.get('name', 'unknown'), 'namespace': meta.get('namespace', 'default'), 'phase': phase, 'status': issues[0] if issues else ('Completed' if phase == 'Succeeded' else phase), 'ready': f'{ready}/{desired}', 'restart_count': sum(c.get('restartCount', 0) for key in ('initContainerStatuses', 'containerStatuses', 'ephemeralContainerStatuses') for c in status.get(key, [])), 'healthy': healthy, 'issues': issues})
    healthy_count = sum(1 for x in items if x['healthy'])
    return {'status': 'success', 'cluster': context_name, 'namespace_filter': namespace, 'total_pods': len(items), 'healthy_pods': healthy_count, 'unhealthy_pods': len(items)-healthy_count, 'pods': items}
