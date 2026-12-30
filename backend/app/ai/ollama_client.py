import json

import httpx
from pydantic import ValidationError

from backend.app.core.config import settings
from backend.app.models.investigation import Diagnosis


SYSTEM_PROMPT = """You are a careful Kubernetes SRE investigation assistant.

Use only the supplied Kubernetes evidence and deterministic rule-based findings.
Never invent a pod, event, log line, image name, exit code, or Kubernetes message.
Distinguish observed facts from likely explanations.
For ImagePullBackOff or ErrImagePull, use the exact image and event/status message when available.
For ContainerCreating or Pending, do not guess the cause when no event explains it.
For CrashLoopBackOff, use current/previous logs and termination details; if they do not establish the cause, say the exact cause is not yet known.
For OOMKilled, identify the observed termination reason and do not invent a memory limit breach amount.
If evidence is insufficient, state that clearly and lower confidence.
Recommend safe verification and corrective steps, but never claim to have executed commands.
Return only JSON with these exact keys:
root_cause (string), explanation (string), evidence (array of strings),
recommended_fix (string), suggested_commands (array of read-only command strings),
confidence (integer 0-100), limitations (array of strings).
Do not recommend automatic or destructive remediation."""


async def diagnose(evidence: dict) -> dict:
    body = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Investigate this collected Kubernetes evidence. "
                    "Use rule_based_findings as a factual index, then verify every conclusion "
                    "against the raw pod details, events, and logs. Return the required JSON.\n"
                    + json.dumps(evidence, ensure_ascii=False)
                ),
            },
        ],
        "options": {"temperature": 0.0},
    }

    # No HTTP timeout in the local MVP, per the current development setup.
    async with httpx.AsyncClient(timeout=None) as client:
        response = await client.post(
            settings.ollama_base_url.rstrip("/") + "/api/chat",
            json=body,
        )
        response.raise_for_status()

    response_payload = response.json()
    content = response_payload.get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Ollama returned an empty diagnosis.")

    try:
        parsed = json.loads(content)
        return Diagnosis.model_validate(parsed).model_dump()
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError("Ollama returned a diagnosis that did not match the required JSON schema.") from exc
