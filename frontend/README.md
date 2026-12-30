# AI Kubernetes Investigator — Frontend

This is a small React + Vite interface for the local FastAPI investigation API.

## Requirements

- Node.js 20.19+ (Node.js 24 is supported by the current Vite requirement).
- FastAPI running at `http://127.0.0.1:8002`.

## Start

From this directory:

```bash
npm install
npm run dev
```

Open http://localhost:5173.

Vite proxies `/api/*` requests to FastAPI on port 8002. No frontend CORS setup is needed.

The page sends one `POST /investigate` request only when you click **Investigate**. It does not poll, auto-refresh, load charts, or modify Kubernetes resources.
