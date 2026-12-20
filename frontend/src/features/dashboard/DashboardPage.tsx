import { useEffect, useState } from "react";
import { Activity, Database, Server, Sparkles } from "lucide-react";
import { apiRequest } from "../../shared/api/client";
import type { HealthReadyDTO } from "../../shared/types/api";

export function DashboardPage() {
  const [health, setHealth] = useState<HealthReadyDTO | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<HealthReadyDTO>("/health/ready")
      .then(setHealth)
      .catch(() => setError("Backend readiness probe is unreachable. Start PostgreSQL, Redis, and FastAPI."));
  }, []);

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Workspace Overview</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Real-time system readiness and module status. No mock AI metrics are displayed.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <div className="grid-3">
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
            <Database size={18} color="#818cf8" />
            <strong>PostgreSQL + pgvector</strong>
          </div>
          <span className={`badge ${health?.checks.database === "ok" ? "badge-ok" : "badge-warn"}`}>
            {health?.checks.database ?? "checking..."}
          </span>
        </div>

        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
            <Server size={18} color="#818cf8" />
            <strong>Redis &amp; Celery Broker</strong>
          </div>
          <span className={`badge ${health?.checks.redis === "ok" ? "badge-ok" : "badge-warn"}`}>
            {health?.checks.redis ?? "checking..."}
          </span>
        </div>

        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
            <Sparkles size={18} color="#818cf8" />
            <strong>LLM Provider</strong>
          </div>
          <span className={`badge ${health?.llm_configured ? "badge-ok" : "badge-warn"}`}>
            {health ? (health.llm_configured ? "configured" : "not configured") : "checking..."}
          </span>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
          <Activity size={18} color="#818cf8" />
          <strong>Foundation Status</strong>
        </div>
        <p className="muted" style={{ margin: 0 }}>
          Authentication, resume upload persistence, PostgreSQL schema with pgvector HNSW indexes,
          and LangGraph orchestration contracts are wired. Proceed to Phase 2 to enable live
          document extraction, Hugging Face NER, and skill indexing workers.
        </p>
      </div>
    </div>
  );
}
