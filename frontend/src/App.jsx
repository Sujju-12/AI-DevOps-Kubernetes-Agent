import { useState } from "react";

const DEFAULT_CONTEXT = "kind-ai-kubernetes-agent-nginx";
const DEFAULT_NAMESPACE = "ai-kubernetes-agent";

function Stat({ label, value, tone = "default" }) {
  return (
    <div className="stat">
      <span className="stat-label">{label}</span>
      <strong className={`stat-value ${tone}`}>{value}</strong>
    </div>
  );
}

function EvidenceSection({ title, count, children }) {
  return (
    <section className="evidence-section">
      <div className="section-heading">
        <h3>{title}</h3>
        <span>{count}</span>
      </div>
      {children}
    </section>
  );
}

function App() {
  const [contextName, setContextName] = useState(DEFAULT_CONTEXT);
  const [namespace, setNamespace] = useState(DEFAULT_NAMESPACE);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function investigate(event) {
    event.preventDefault();
    setError("");
    setResult(null);

    if (!contextName.trim()) {
      setError("Enter a Kubernetes context name.");
      return;
    }

    setLoading(true);
    try {
      const response = await fetch("/api/investigate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          context_name: contextName.trim(),
          namespace: namespace.trim() || null,
        }),
      });

      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(
          typeof payload.detail === "string"
            ? payload.detail
            : `Investigation failed (HTTP ${response.status}). Check the FastAPI terminal.`,
        );
      }
      if (!payload.diagnosis) {
        throw new Error("The API returned evidence without a diagnosis.");
      }
      setResult(payload);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to reach the investigation API.",
      );
    } finally {
      setLoading(false);
    }
  }

  const evidence = result?.evidence ?? {};
  const pods = evidence.pods?.pods ?? [];
  const events = evidence.events?.events ?? [];
  const warningEvents = events.filter((item) => item.type === "Warning");
  const logPods = evidence.logs?.pods ?? [];
  const logEntries = logPods.flatMap((pod) =>
    (pod.containers ?? []).flatMap((container) =>
      ["current", "previous"]
        .map((kind) => ({
          pod: pod.pod,
          namespace: pod.namespace,
          container: container.name,
          kind,
          log: container[kind],
        }))
        .filter((item) => item.log?.available && item.log?.content),
    ),
  );
  const diagnosis = result?.diagnosis;

  return (
    <main className="page-shell">
      <header className="topbar">
        <div className="brand-mark">K</div>
        <div>
          <p className="eyebrow">LOCAL DEVOPS TOOL</p>
          <h1>AI Kubernetes Investigator</h1>
        </div>
        <span className="read-only-label">Read-only investigation</span>
      </header>

      <section className="intro">
        <p className="eyebrow">CLUSTER DIAGNOSTICS</p>
        <h2>Find out what is wrong with your workloads.</h2>
        <p>
          Collect pod status, Kubernetes events and available container logs.
          Ollama analyses that evidence and returns a diagnosis.
        </p>
      </section>

      <form className="investigation-form" onSubmit={investigate}>
        <div className="field">
          <label htmlFor="context">Kubernetes context</label>
          <input
            id="context"
            value={contextName}
            onChange={(event) => setContextName(event.target.value)}
            autoComplete="off"
            spellCheck="false"
            required
          />
        </div>
        <div className="field">
          <label htmlFor="namespace">Namespace</label>
          <input
            id="namespace"
            value={namespace}
            onChange={(event) => setNamespace(event.target.value)}
            autoComplete="off"
            spellCheck="false"
            placeholder="All namespaces"
          />
        </div>
        <button type="submit" disabled={loading}>
          {loading ? "Investigating…" : "Investigate"}
        </button>
      </form>

      <p className="helper-text">
        One request per click. No polling, automatic refresh or workload changes.
      </p>

      {loading && (
        <div className="notice" role="status">
          Collecting Kubernetes evidence and waiting for the local Ollama model.
          The first model response can take longer while the model loads.
        </div>
      )}

      {error && (
        <div className="error-box" role="alert">
          <strong>Investigation failed</strong>
          <p>{error}</p>
          <span>Check that FastAPI is running on port 8002 and Ollama is available.</span>
        </div>
      )}

      {diagnosis && (
        <div className="results">
          <section className="diagnosis-card">
            <div className="result-heading">
              <div>
                <p className="eyebrow">INVESTIGATION RESULT</p>
                <h2>Diagnosis</h2>
              </div>
              <span className="confidence">
                {diagnosis.confidence}% confidence
              </span>
            </div>

            <h3 className="root-cause">{diagnosis.root_cause}</h3>
            <p className="explanation">{diagnosis.explanation}</p>

            <div className="result-block">
              <h4>Evidence supporting the diagnosis</h4>
              {diagnosis.evidence?.length ? (
                <ul>
                  {diagnosis.evidence.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted">No supporting evidence was returned.</p>
              )}
            </div>

            <div className="result-block fix-block">
              <h4>Recommended next step</h4>
              <p>{diagnosis.recommended_fix}</p>
            </div>

            {diagnosis.suggested_commands?.length > 0 && (
              <div className="result-block">
                <h4>Read-only verification commands</h4>
                <div className="command-list">
                  {diagnosis.suggested_commands.map((command, index) => (
                    <code key={index}>{command}</code>
                  ))}
                </div>
              </div>
            )}

            {diagnosis.limitations?.length > 0 && (
              <details className="limitations">
                <summary>Investigation limitations</summary>
                <ul>
                  {diagnosis.limitations.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              </details>
            )}
          </section>

          <section className="evidence-overview">
            <div className="section-heading">
              <div>
                <p className="eyebrow">COLLECTED FROM KUBERNETES</p>
                <h2>Evidence overview</h2>
              </div>
              <span className="cluster-label">{result.cluster}</span>
            </div>
            <div className="stats-grid">
              <Stat label="Pods inspected" value={pods.length} />
              <Stat
                label="Unhealthy pods"
                value={evidence.pods?.unhealthy_pods ?? 0}
                tone={evidence.pods?.unhealthy_pods > 0 ? "warning" : "good"}
              />
              <Stat label="Events collected" value={events.length} />
              <Stat label="Warning events" value={warningEvents.length} tone="warning" />
              <Stat label="Log excerpts" value={logEntries.length} />
            </div>
          </section>

          <EvidenceSection title="Pods" count={pods.length}>
            {pods.length === 0 ? (
              <p className="muted">No pods were returned for this scope.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Pod</th>
                      <th>Status</th>
                      <th>Ready</th>
                      <th>Container / image</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pods.map((pod) => (
                      <tr key={`${pod.namespace}/${pod.name}`}>
                        <td>
                          <strong>{pod.name}</strong>
                          <small>{pod.namespace}</small>
                        </td>
                        <td>
                          <span className={`status-text ${pod.healthy ? "good" : "warning"}`}>
                            {pod.status}
                          </span>
                        </td>
                        <td>{pod.ready}</td>
                        <td>
                          {(pod.containers ?? []).map((container) => (
                            <div className="container-line" key={container.name}>
                              <strong>{container.name}</strong>
                              <small>{container.image ?? "Image not reported"}</small>
                              {container.message && <small>{container.message}</small>}
                            </div>
                          ))}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </EvidenceSection>

          <EvidenceSection title="Kubernetes events" count={events.length}>
            {events.length === 0 ? (
              <p className="muted">No events were returned for this scope.</p>
            ) : (
              <div className="event-list">
                {events.slice(0, 12).map((item, index) => (
                  <article className="event-row" key={item.name ?? index}>
                    <span className={`event-type ${item.type === "Warning" ? "warning" : "normal"}`}>
                      {item.type}
                    </span>
                    <div>
                      <strong>{item.reason ?? "Event"}</strong>
                      <p>{item.message}</p>
                      <small>
                        {item.involved_object?.kind} / {item.involved_object?.name}
                        {item.namespace ? ` · ${item.namespace}` : ""}
                      </small>
                    </div>
                    <span className="event-count">×{item.count ?? 1}</span>
                  </article>
                ))}
                {events.length > 12 && (
                  <p className="muted">Showing the 12 most recent events.</p>
                )}
              </div>
            )}
          </EvidenceSection>

          <EvidenceSection title="Available container logs" count={logEntries.length}>
            {logEntries.length === 0 ? (
              <p className="muted">
                No container log excerpts were available. Containers that have not
                started cannot produce logs; their pod events and status are used instead.
              </p>
            ) : (
              <div className="log-list">
                {logEntries.slice(0, 8).map((entry, index) => (
                  <details className="log-item" key={index}>
                    <summary>
                      {entry.pod} · {entry.container} · {entry.kind} logs
                    </summary>
                    <pre>{entry.log.content.slice(-3000)}</pre>
                  </details>
                ))}
              </div>
            )}
          </EvidenceSection>
        </div>
      )}

      <footer>
        AI Kubernetes Investigator · Local FastAPI + Ollama · No automatic remediation
      </footer>
    </main>
  );
}

export default App;
