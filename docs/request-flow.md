# Investigation Request Flow

This document describes the implemented request path for `POST /investigate`.

## 1. Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React + Vite
    participant API as FastAPI
    participant Pods as Pod Inspector
    participant Events as Events Collector
    participant Logs as Logs Collector
    participant Findings as Findings Builder
    participant K8s as Kubernetes API via kubectl
    participant LLM as Ollama (Qwen 2.5 3B)

    User->>UI: Enter context + namespace; click Investigate
    UI->>API: POST /api/investigate (Vite proxy to :8002)
    API->>API: Validate InvestigationRequest
    API->>Pods: inspect_pods(context, namespace)
    Pods->>K8s: kubectl get pods -o json
    K8s-->>Pods: Pod specs + status JSON
    Pods-->>API: Pod/container evidence
    API->>Events: collect_events(context, namespace)
    Events->>K8s: kubectl get events -o json
    K8s-->>Events: Kubernetes Events JSON
    Events-->>API: Event evidence
    API->>Logs: collect_pod_logs(context, pod evidence)
    Logs->>K8s: kubectl logs (current / previous where available)
    K8s-->>Logs: Log text or command error
    Logs-->>API: Available logs + availability notes
    API->>Findings: build_findings(pods, events, logs)
    Findings-->>API: Deterministic findings
    API->>LLM: HTTP POST /api/chat with evidence JSON
    LLM-->>API: Diagnosis JSON
    API->>API: Validate response with Pydantic Diagnosis
    API-->>UI: Evidence + diagnosis JSON
    UI-->>User: Render diagnosis and evidence
```

## 2. Request sent by the browser

The user chooses a Kubernetes context and namespace and clicks **Investigate**. The frontend sends one request:

```http
POST /api/investigate
Content-Type: application/json
```

```json
{
  "context_name": "kind-ai-kubernetes-agent-nginx",
  "namespace": "ai-kubernetes-agent"
}
```

Vite's development proxy removes the `/api` prefix and forwards the request to FastAPI at `http://127.0.0.1:8002/investigate`. The UI does not poll the API or call Ollama.

## 3. FastAPI receives and validates it

The route in `backend/app/api/routes.py` receives an `InvestigationRequest`. Pydantic checks that the context name is present and within its length limit. The configured kubeconfig path comes from `.env` via `backend/app/core/config.py`.

The request's context name is passed explicitly to every collector. The backend does not rely on whichever context happens to be current in the terminal.

## 4. Python collects Kubernetes evidence

The route calls `collect_evidence()` in `backend/app/kubernetes/evidence_collector.py`. This orchestrates three collectors:

### A. Pod Inspector — `pod_inspector.py`

Runs a read-only command equivalent to:

```bash
kubectl --context <context> get pods -n <namespace> -o json
```

It extracts pod phase, readiness, container image, waiting/running/terminated state, current reason and message, restart count, previous termination reason, exit codes, node placement, pod IP, owner references and pod conditions. When the namespace is omitted, the collector reads pods across namespaces.

### B. Events Collector — `events_collector.py`

Runs:

```bash
kubectl --context <context> get events -n <namespace> -o json
```

It keeps event type, reason, message, object identity, count, source and observed timestamp. It returns up to 200 of the most recently observed events. When the namespace is omitted, it reads events across namespaces.

**Why Events matter:** a container in `ImagePullBackOff` has not started, so it normally has no application logs. Kubernetes Events often provide the concrete image-pull or scheduling explanation.

### C. Logs Collector — `logs_collector.py`

For each inspected container, it requests up to the last 100 lines when current logs are available and requests previous-instance logs when the restart count is greater than zero. Each returned log excerpt is capped at 12,000 characters.

Log retrieval is best-effort. A container that has never started cannot produce application logs; the collector records that limitation rather than claiming logs were found.

## 5. Python correlates evidence

`findings.py` creates deterministic observations for each unhealthy pod. It matches Events using the involved object's kind, pod name and namespace, then attaches available current/previous log excerpts for that same pod.

This step is ordinary Python logic, not an LLM decision. It gives the model a compact index of relevant observations alongside the raw evidence.

## 6. Ollama analyses the evidence

`ollama_client.py` sends the collected evidence to the local Ollama chat endpoint:

```text
POST http://localhost:11434/api/chat
model: qwen2.5:3b
stream: false
format: json
temperature: 0.0
```

The system instructions require the model to use only the supplied evidence, distinguish observed facts from likely explanations, state when evidence is insufficient, and avoid claiming it executed commands. Ollama does not receive the kubeconfig file and does not run kubectl.

## 7. Python validates and returns the diagnosis

The response content is parsed as JSON and validated against the Pydantic `Diagnosis` model. Required fields include:

- `root_cause`
- `explanation`
- `evidence`
- `recommended_fix`
- `suggested_commands`
- `confidence` (0–100)
- `limitations`

If the model returns empty or schema-invalid content, the request fails instead of silently presenting malformed output as a valid diagnosis.

FastAPI returns a JSON response containing the cluster, namespace, raw evidence and validated diagnosis. The React page renders the diagnosis first, followed by pod, event and available-log evidence.

## 8. What the agent does not do

The current investigation path is read-only. It does not:

- Restart or delete pods.
- Patch or scale Deployments.
- Change images or manifests.
- Apply a suggested command.
- Store investigation history in a database.
- Run continuous background monitoring.

Suggested commands are displayed for a human to review and execute independently.

## 9. Latency and resource considerations

The request is synchronous and runs the evidence collection steps before waiting for Ollama. Time can be spent in Kubernetes API calls, log retrieval and local model generation. The browser itself does not run the model.

The UI sends no polling requests, and the Vite/React frontend uses no charting or server-rendering framework. On a resource-constrained laptop, Ollama inference is likely to be the largest memory and response-time cost.

The local MVP currently has no explicit subprocess timeout and uses an HTTPX client with `timeout=None`. This avoids an arbitrary cutoff for local inference but means a stalled dependency can leave a request waiting. Add explicit configurable timeouts and operational safeguards before production deployment.
