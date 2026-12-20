import { FileSearch } from "lucide-react";
import { EmptyState } from "../../shared/components/EmptyState";

export function AnalysisPage() {
  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Resume Analysis &amp; Error Detection</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Diagnostics, ATS scoring, and context-aware improvement recommendations.
        </p>
      </div>
      <EmptyState
        icon={<FileSearch size={32} />}
        title="Analysis pipeline pending Phase 2–3 wiring"
        description="Once the Celery ingestion and LLM evaluation workers are connected, real rubric diagnostics and rewrite suggestions will appear here."
      />
    </div>
  );
}
