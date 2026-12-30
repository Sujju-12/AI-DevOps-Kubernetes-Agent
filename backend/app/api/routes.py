from fastapi import APIRouter, HTTPException, Query
from loguru import logger

from backend.app.ai.ollama_client import diagnose
from backend.app.core.config import settings
from backend.app.kubernetes.cluster_service import discover_contexts, validate_context
from backend.app.kubernetes.evidence_collector import collect_evidence
from backend.app.kubernetes.kubectl import KubectlError
from backend.app.kubernetes.pod_inspector import inspect_pods
from backend.app.models.investigation import InvestigationRequest, InvestigationResponse

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "healthy", "service": "ai-kubernetes-agent"}


@router.get("/clusters")
def get_clusters():
    try:
        return discover_contexts(settings.kubeconfig_path)
    except KubectlError as exc:
        logger.exception("Cluster discovery failed")
        raise HTTPException(status_code=502, detail="Cluster discovery failed.") from exc


@router.post("/clusters/validate")
def post_validate(context_name: str = Query(..., min_length=1)):
    try:
        return validate_context(context_name, settings.kubeconfig_path)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except KubectlError as exc:
        raise HTTPException(status_code=502, detail="Cluster validation failed.") from exc


@router.get("/clusters/pods")
def get_pods(context_name: str = Query(..., min_length=1), namespace: str | None = None):
    try:
        return inspect_pods(context_name, settings.kubeconfig_path, namespace)
    except KubectlError as exc:
        logger.exception("Pod inspection failed")
        raise HTTPException(status_code=502, detail="Pod inspection failed.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/investigate", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    try:
        evidence = collect_evidence(
            request.context_name,
            settings.kubeconfig_path,
            request.namespace,
        )
        diagnosis = await diagnose(evidence)
        return {
            "status": "success",
            "cluster": request.context_name,
            "namespace": request.namespace,
            "evidence": evidence,
            "diagnosis": diagnosis,
        }
    except KubectlError as exc:
        logger.exception("Kubernetes evidence collection failed")
        raise HTTPException(status_code=502, detail="Unable to collect Kubernetes evidence.") from exc
    except Exception as exc:
        logger.exception("Investigation failed")
        raise HTTPException(
            status_code=502,
            detail="Investigation or local LLM request failed. Check the backend logs for details.",
        ) from exc
