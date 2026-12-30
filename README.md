# AI DevOps Kubernetes Agent — Local MVP

This branch contains a small local MVP. The repo's default branch is unchanged.

## Setup

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
```

Set `KUBECONFIG_PATH` in `.env` to the kubeconfig visible to the FastAPI process. Start Ollama and ensure the configured model exists:

```bash
ollama serve
ollama pull qwen2.5:3b
```

Start the API from the repository root:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8001
```

Swagger UI: http://localhost:8001/docs

## API

- `GET /health`
- `GET /clusters`
- `POST /clusters/validate?context_name=...`
- `GET /clusters/pods?context_name=...` (optionally `&namespace=ai-kubernetes-agent`)
- `POST /investigate` with `{"context_name":"your-context","namespace":"ai-kubernetes-agent"}`

## Demo workload

```bash
kubectl apply -f k8s-manifests/
kubectl -n ai-kubernetes-agent get deploy,pods,svc
```

The namespace manifest targets the existing ai-kubernetes-agent namespace. The other manifests create a two-replica Nginx Deployment and an internal ClusterIP Service there.

## Investigation evidence

The `POST /investigate` endpoint collects evidence in this order:

1. Pod inventory and status, including container images, waiting/termination reasons and messages, restart counts, node placement and pod conditions.
2. Kubernetes Events in the requested namespace (or across namespaces when no namespace is supplied).
3. Best-effort current and previous container logs, capped at the latest 100 lines per container. Containers that have not started cannot provide logs; the collector records that limitation instead of treating it as a collection failure.
4. Deterministic rule-based findings that link each unhealthy pod to its matching events and available logs.

Python sends the evidence and findings to local Ollama through HTTPX. Python validates the model's JSON diagnosis before returning it. If evidence does not establish an exact cause, the agent must report that uncertainty instead of guessing.

The LLM does not receive kubeconfig credentials and does not execute commands. Suggested commands are read-only recommendations for a human to review. The investigation only reads cluster state; it does not modify workloads.

## Important

This is a local development MVP, not an enterprise-ready service. It intentionally keeps command execution simple for the learning environment. Before enterprise deployment, add bounded command execution, auth, least-privilege RBAC, audit logging, redaction and resource limits. Supabase Auth and persistence come after the local Python → Kubernetes → Ollama loop works.
