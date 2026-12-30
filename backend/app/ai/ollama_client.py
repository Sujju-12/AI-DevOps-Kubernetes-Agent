import json
import httpx

from backend.app.core.config import settings


SYSTEM_PROMPT = """You are a careful Kubernetes SRE assistant.
Use only the supplied cluster evidence. Do not invent logs, events, resources, or root causes.
Explain the most likely cause and cite the exact evidence. If evidence is insufficient, say so.
Never claim you executed commands. Recommend read-only verification first.
Return only JSON with keys: root_cause, explanation, evidence (array of strings),
recommended_fix, suggested_commands (array of strings), confidence (integer 0-100),
limitations (array of strings). Suggested commands must be read-only. Do not suggest
automatic destructive remediation."""


async def diagnose(evidence: dict) -> dict:
    url = settings.ollama_base_url.rstrip("/") + "/api/chat"
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Analyze this Kubernetes evidence and return the requested JSON diagnosis:\n" + json.dumps(evidence, ensure_ascii=False)},
        ],
        "options": {"temperature": 0.1},
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
    result = response.json()
    return json.loads(result["message"]["content"])
