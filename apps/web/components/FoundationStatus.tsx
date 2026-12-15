"use client";

import { useEffect, useState } from "react";
import { Button } from "@techlit/ui";
import type { HealthStatus, MediaModelResponse } from "@techlit/contracts";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

type LoadState =
  | { status: "loading" }
  | { status: "ready"; health: HealthStatus; providers: MediaModelResponse[] }
  | { status: "error"; message: string };

export function FoundationStatus() {
  const [state, setState] = useState<LoadState>({ status: "loading" });

  async function refresh() {
    setState({ status: "loading" });
    try {
      const [healthResponse, providersResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/health/live`),
        fetch(`${API_BASE_URL}/v1/providers/media`)
      ]);
      if (!healthResponse.ok || !providersResponse.ok) {
        throw new Error(`API returned ${healthResponse.status}/${providersResponse.status}`);
      }
      const health = (await healthResponse.json()) as HealthStatus;
      const providers = (await providersResponse.json()) as MediaModelResponse[];
      setState({ status: "ready", health, providers });
    } catch (error) {
      setState({
        status: "error",
        message: error instanceof Error ? error.message : "Unable to reach the API."
      });
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <section className="panel stack" aria-live="polite">
      <div>
        <h2>Foundation status</h2>
        <p className="muted">API: {API_BASE_URL}</p>
      </div>
      {state.status === "loading" ? <p>Checking API…</p> : null}
      {state.status === "error" ? <p role="alert">{state.message}</p> : null}
      {state.status === "ready" ? (
        <div className="status-grid">
          <article className="status-card">
            <strong>{state.health.service}</strong>
            <p className="muted">Health: {state.health.status}</p>
          </article>
          {state.providers.map((provider) => (
            <article className="status-card" key={provider.id}>
              <strong>{provider.id}</strong>
              <p className="muted">
                {provider.modality} · {provider.adapters.join(", ")}
              </p>
            </article>
          ))}
        </div>
      ) : null}
      <div>
        <Button variant="primary" onClick={() => void refresh()}>
          Refresh status
        </Button>
      </div>
    </section>
  );
}
