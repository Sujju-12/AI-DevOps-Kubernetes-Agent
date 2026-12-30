import json
from backend.app.kubernetes.kubectl import run_kubectl

def discover_contexts(kubeconfig_path: str = '') -> dict:
    names = run_kubectl(['config', 'get-contexts', '-o', 'name'], kubeconfig_path)
    current = run_kubectl(['config', 'view', '-o', 'jsonpath={.current-context}'], kubeconfig_path).strip()
    contexts = [x.strip() for x in names.splitlines() if x.strip()]
    return {'status': 'success', 'current_context': current or None, 'clusters': [{'name': x, 'current': x == current} for x in contexts]}

def validate_context(context_name: str, kubeconfig_path: str = '') -> dict:
    contexts = discover_contexts(kubeconfig_path)['clusters']
    if context_name not in {x['name'] for x in contexts}:
        raise ValueError('Unknown Kubernetes context.')
    version = json.loads(run_kubectl(['--context', context_name, 'get', '--raw=/version'], kubeconfig_path))
    return {'context_name': context_name, 'status': 'reachable', 'server_version': version.get('gitVersion'), 'message': 'Kubernetes API server responded successfully.'}
