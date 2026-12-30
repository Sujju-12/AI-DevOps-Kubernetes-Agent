# AI Kubernetes Troubleshooting Agent — Local MVP

A focused local tool that investigates Kubernetes workloads with Python/FastAPI and uses Ollama for a diagnosis.

The default `main` branch is unchanged. Use `development/mvp-local-ollama` for this MVP.

## What it does

1. Python reads pod status and container details from the selected Kubernetes context and namespace.
2. Python collects Kubernetes Events and available current/previous container logs.
3. A deterministic findings step links unhealthy pods with their matching events and logs.
4. Ollama analyses this evidence and returns a structured diagnosis.
5. The lightweight frontend displays the result.

The agent is read-only. It does not restart, patch, delete, scale, or otherwise change Kubernetes resources.

## Backend setup

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Configure `.env` with your local kubeconfig and Ollama model:

```bash
KUBECONFIG_PATH=/home/your-user/.kube/config
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
```

Start Ollama and ensure the model is available:

```bash
ollama serve
ollama pull qwen2.5:3b
```

Start FastAPI from the repository root:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8002
```

API docs: http://localhost:8002/docs

## Frontend setup

The frontend is a small React + Vite app. It deliberately avoids Next.js server rendering, component libraries, charts, polling, and background refresh.

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

Vite proxies `/api` requests to FastAPI at `http://127.0.0.1:8002`, so browser CORS configuration is not required. The browser sends one investigation request only after you click **Investigate**.

Node.js requirement for the current Vite release: 20.19+ or 22.12+. Node.js 24 is supported. See the [official Vite setup guide](https://vite.dev/guide/).

## Kubernetes demo

The manifests target the existing `ai-kubernetes-agent` namespace:

```bash
kubectl config use-context kind-ai-kubernetes-agent-nginx
kubectl apply -f k8s-manifests/
kubectl -n ai-kubernetes-agent get deployments,pods,services
```

The demo creates a two-replica Nginx Deployment and a ClusterIP Service alongside existing resources in that namespace.

## Investigation API

`POST /investigate`:

```json
{
  "context_name": "kind-ai-kubernetes-agent-nginx",
  "namespace": "ai-kubernetes-agent"
}
```

The response includes raw collected pod, event, and log evidence, deterministic findings, and the validated Ollama diagnosis.

## Development scope

This is a local learning MVP, not an enterprise-ready service. Before production use, add authentication, least-privilege Kubernetes RBAC, audit logging, secret/data redaction, bounded subprocess execution, and resource limits. Keep the initial scope focused on making evidence collection and diagnosis reliable.
