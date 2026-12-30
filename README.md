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

## Architecture

Python/FastAPI gathers Kubernetes evidence with read-only `kubectl` commands. It sends that evidence to a local Ollama model through HTTPX. The model returns a JSON diagnosis; Python validates the response shape and FastAPI returns it to the caller.

The LLM does not receive kubeconfig credentials and does not execute commands. Suggested commands are recommendations for a human to review.

## Important

This is a local development MVP, not an enterprise-ready service. It intentionally keeps command execution simple for the learning environment. Before enterprise deployment, add bounded command execution, auth, least-privilege RBAC, audit logging, redaction and resource limits. Supabase Auth and persistence come after the local Python → Kubernetes → Ollama loop works.
