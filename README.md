# AI Kubernetes Troubleshooting Agent

A local MVP that investigates Kubernetes workload health using **Python, FastAPI, kubectl, and Ollama**. A small **React + Vite** frontend lets an engineer trigger an investigation and review the collected evidence and diagnosis.

> **Project status: paused local MVP.** The code and request flow are documented on `development/mvp-local-ollama`. Local end-to-end verification of the expanded investigation collectors and frontend was not completed because the development laptop has limited RAM and disk capacity. This repository does not claim production readiness.

The default `main` branch has not been changed.

## Problem this project addresses

When a Kubernetes workload fails, engineers often have to inspect pods, describe resources, search events, and read current or previous container logs separately. This project brings those read-only evidence sources into one investigation request, correlates evidence for unhealthy pods, and asks a local language model to explain what the evidence suggests.

The goal is to **reduce manual first-line troubleshooting effort**, not to replace an engineer or automatically repair a cluster.

## What is included

- **Kubernetes lab:** Kind, using the existing context `kind-ai-kubernetes-agent-nginx`.
- **Demo workload:** a two-replica Nginx Deployment and ClusterIP Service in the existing `ai-kubernetes-agent` namespace.
- **Backend:** Python 3 and FastAPI.
- **Cluster access:** `kubectl` subprocess calls using the selected context and local kubeconfig.
- **Evidence collection:** pod/container status, Kubernetes Events, and available current/previous container logs.
- **Findings:** deterministic Python logic that associates unhealthy pods with matching events and collected logs.
- **LLM:** Ollama with `qwen2.5:3b`, called through HTTPX.
- **Frontend:** React + Vite, with one manual Investigate action and no polling or background refresh.

## Request flow

The full sequence, including which component owns each step, is in **[docs/request-flow.md](docs/request-flow.md)**.

At a glance:

```mermaid
flowchart TD
    A["Engineer clicks Investigate"] --> B["React frontend"]
    B --> C["Vite /api proxy"]
    C --> D["FastAPI POST /investigate"]
    D --> E["Validate context and namespace"]
    E --> F["Pod Inspector: kubectl get pods -o json"]
    F --> G["Events Collector: kubectl get events -o json"]
    G --> H["Logs Collector: current / previous logs when available"]
    H --> I["Findings: correlate pod + event + log evidence"]
    I --> J["HTTPX sends evidence to Ollama /api/chat"]
    J --> K["Qwen 2.5 3B returns JSON diagnosis"]
    K --> L["Pydantic validates Diagnosis"]
    L --> M["FastAPI returns evidence + diagnosis"]
    M --> N["React renders the result"]
```

### Important behavior

1. The browser makes **one request only when the user clicks Investigate**.
2. FastAPI chooses the cluster using the submitted `context_name`; the current kubeconfig context is not silently substituted.
3. Python gathers evidence with read-only Kubernetes commands. The kubeconfig is used by the backend process and is not sent to Ollama.
4. A container that has never started cannot produce logs. For cases such as `ImagePullBackOff`, pod status and Kubernetes Events are the primary evidence.
5. Ollama does not execute shell commands or change Kubernetes resources. Its diagnosis is returned as structured JSON and validated by Pydantic before the API responds.
6. The agent does not automatically restart, patch, delete, or scale workloads.

## Repository layout

| Path | Responsibility |
|---|---|
| `backend/app/api/routes.py` | FastAPI routes, including `POST /investigate` |
| `backend/app/kubernetes/kubectl.py` | Runs kubectl commands and normalizes command failures |
| `backend/app/kubernetes/pod_inspector.py` | Collects pod, container, condition, image, readiness and restart details |
| `backend/app/kubernetes/events_collector.py` | Collects Kubernetes Events |
| `backend/app/kubernetes/logs_collector.py` | Collects available current and previous container logs |
| `backend/app/kubernetes/findings.py` | Correlates unhealthy pods with related evidence |
| `backend/app/kubernetes/evidence_collector.py` | Orchestrates the evidence collectors |
| `backend/app/ai/ollama_client.py` | Calls Ollama and validates the returned diagnosis |
| `backend/app/models/investigation.py` | Request and response schemas |
| `backend/tests/` | Unit tests for collectors and API behavior |
| `k8s-manifests/` | Nginx demo namespace, Deployment and Service |
| `frontend/src/App.jsx` | One-page investigation interface |
| `frontend/vite.config.js` | Local development server and API proxy |

## Local setup

### Requirements

- Python 3.10+ (use a version compatible with the pinned dependencies).
- Node.js 20.19+ or 22.12+ for the current Vite toolchain; Node.js 24 is suitable.
- `kubectl` and a reachable Kubernetes cluster.
- Ollama with the `qwen2.5:3b` model.
- Enough available memory and disk space for the local LLM and development toolchain. Actual usage depends on the model quantization and host configuration.

### 1. Backend environment

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Create `.env` (do not commit local credentials):

```dotenv
KUBECONFIG_PATH=/home/your-user/.kube/config
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
```

Use the real absolute path to the kubeconfig available to the FastAPI process.

### 2. Start Ollama

If Ollama is not already running:

```bash
ollama serve
```

Download the model once:

```bash
ollama pull qwen2.5:3b
ollama list
```

Check that the API responds:

```bash
curl http://localhost:11434/api/tags
```

### 3. Start FastAPI

From the repository root, in a terminal with the virtual environment activated:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8002
```

Health check: `http://localhost:8002/health`

Interactive API documentation: `http://localhost:8002/docs`

### 4. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Vite forwards requests from `/api/*` to FastAPI at `http://127.0.0.1:8002`. The frontend does not need to call Ollama directly.

## Run an investigation

The frontend defaults to the lab context and namespace. The same request can be sent directly to FastAPI:

```bash
curl -sS -X POST http://localhost:8002/investigate \
  -H "Content-Type: application/json" \
  -d '{
    "context_name": "kind-ai-kubernetes-agent-nginx",
    "namespace": "ai-kubernetes-agent"
  }'
```

The response contains:

- `evidence.pods`: inspected pods and detailed container status.
- `evidence.events`: Kubernetes Events in the requested scope.
- `evidence.logs`: available current and previous container logs.
- `evidence.rule_based_findings`: deterministic observations for unhealthy pods.
- `diagnosis`: the validated Ollama response (root cause, explanation, cited evidence, suggested next steps, read-only commands, confidence and limitations).

Other API routes:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Backend health |
| GET | `/clusters` | List contexts in the configured kubeconfig |
| POST | `/clusters/validate?context_name=...` | Check whether a context is reachable |
| GET | `/clusters/pods?context_name=...&namespace=...` | Inspect pods without calling the LLM |
| POST | `/investigate` | Collect evidence and request a diagnosis |

## Demo workload

The manifests target the existing `ai-kubernetes-agent` namespace; they do not create a separate demo namespace.

```bash
kubectl config use-context kind-ai-kubernetes-agent-nginx
kubectl apply -f k8s-manifests/
kubectl -n ai-kubernetes-agent get deployments,pods,services
```

The namespace already contained other application resources during development. The Nginx resources are named `nginx-demo`; the investigation request inspects the selected namespace, not only Nginx.

## Performance and known limitations

- The frontend is intentionally small: no Next.js server rendering, chart library, polling, auto-refresh, animation framework, or background requests.
- Investigation is synchronous. Request time is mainly spent waiting for Kubernetes API calls and local Ollama inference; the frontend itself does not make the model run faster.
- The current local MVP has no explicit subprocess or HTTP request timeout. This avoids cutting off slow local inference, but a stalled Kubernetes or Ollama call can leave an investigation waiting. Add configurable bounded timeouts before production use.
- Logs are best-effort. A container that has not started has no logs to collect; status and Events must be used instead.
- A language model can still make reasoning mistakes. Treat its output as assistance, verify the cited raw evidence, and do not apply suggested changes blindly.
- Authentication, persistence, multi-user access, RBAC hardening, audit trail, secret/log redaction, resource limits and production observability are not implemented.

## Verification status

The initial backend test suite passed before the additional event/log collectors and lightweight frontend were added. The expanded collector tests and the frontend build were **not rerun end-to-end on the resource-constrained laptop**. Run the tests and build on a machine with sufficient resources before relying on this project.

## Project scope

This repository is a learning prototype demonstrating the request path:

**Browser → FastAPI → Python kubectl evidence collection → findings correlation → Ollama → validated API response → browser.**

The project is intentionally paused at this documented MVP. Resume implementation and verification on a better-resourced machine before describing it as production-ready.
