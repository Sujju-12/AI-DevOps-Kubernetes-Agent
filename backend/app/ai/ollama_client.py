import json
import httpx
from backend.app.core.config import settings

SYSTEM_PROMPT = '''You are a careful Kubernetes SRE assistant. Use only supplied evidence. Do not invent logs, events, resources, or root causes. Cite exact evidence. If evidence is insufficient, say so. Never claim commands were executed. Recommend read-only verification first. Return only JSON with keys: root_cause, explanation, evidence (array), recommended_fix, suggested_commands (read-only array), confidence (integer 0-100), limitations (array). Do not recommend automatic destructive remediation.'''

async def diagnose(evidence: dict) -> dict:
    body = {
        'model': settings.ollama_model,
        'stream': False,
        'format': 'json',
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {
                'role': 'user',
                'content': 'Analyze this Kubernetes evidence and return the requested JSON diagnosis:\\n'
                + json.dumps(evidence),
            },
        ],
        'options': {'temperature': 0.1},
    }

    # No client timeout in the local MVP: small local models can take longer
    # on first load or when the machine is under resource pressure.
    async with httpx.AsyncClient(timeout=None) as client:
        response = await client.post(
            settings.ollama_base_url.rstrip('/') + '/api/chat',
            json=body,
        )
        response.raise_for_status()

    return json.loads(response.json()['message']['content'])
