import { useEffect, useState } from "react";
import { FileSearch, Play } from "lucide-react";
import { Link } from "react-router-dom";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { AuditSuggestionDTO, ResumeDTO, ResumeEvaluationDTO } from "../../shared/types/api";

export function AnalysisPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<string>("");
  const [report, setReport] = useState<ResumeEvaluationDTO | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<ResumeDTO[]>("/resumes")
      .then((list) => {
        setResumes(list);
        if (list[0]) setSelectedResumeId(list[0].id);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load resumes."));
  }, []);

  useEffect(() => {
    if (!selectedResumeId) return;
    setReport(null);
    apiRequest<ResumeEvaluationDTO>(`/analysis/resumes/${selectedResumeId}`)
      .then(setReport)
      .catch(() => setReport(null));
  }, [selectedResumeId]);

  const handleRunAudit = async () => {
    if (!selectedResumeId) return;
    setError(null);
    setRunning(true);
    try {
      const data = await apiRequest<ResumeEvaluationDTO>(`/analysis/resumes/${selectedResumeId}`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      setReport(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Audit failed. Make sure the resume is processed first.");
    } finally {
      setRunning(false);
    }
  };

  // Group suggestions by section_name for section-by-section report
  const bySection = (report?.audit_suggestions ?? []).reduce<Record<string, AuditSuggestionDTO[]>>((acc, item) => {
    acc[item.section_name] = acc[item.section_name] ?? [];
    acc[item.section_name].push(item);
    return acc;
  }, {});

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Resume Analysis Report</h1>
          <p className="muted" style={{ marginTop: 6 }}>
            Section-by-section LangGraph audit with explainable rubric scoring.
          </p>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <select
            className="input"
            style={{ width: 240 }}
            value={selectedResumeId}
            onChange={(e) => setSelectedResumeId(e.target.value)}
          >
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>{r.title}</option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-primary"
            disabled={!selectedResumeId || running}
            onClick={() => void handleRunAudit()}
          >
            <Play size={15} />
            <span>{running ? "Auditing..." : "Run Audit Agent"}</span>
          </button>
        </div>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      {!report ? (
        <EmptyState
          icon={<FileSearch size={32} />}
          title="No audit report for this resume yet"
          description="Select a processed resume and click 'Run Audit Agent' to evaluate 13 quality dimensions."
        />
      ) : (
        <>
          <div className="grid-3">
            <div className="card">
              <div className="label">Overall Rubric Score</div>
              <div className="stat-value">{report.overall_score?.toFixed(1) ?? "—"}/100</div>
            </div>
            <div className="card">
              <div className="label">Clarity &amp; Completeness</div>
              <div className="stat-value">
                {report.clarity_score?.toFixed(0) ?? "—"} / {report.ats_score?.toFixed(0) ?? "—"}
              </div>
            </div>
            <div className="card">
              <div className="label">Impact &amp; Formatting</div>
              <div className="stat-value">
                {report.impact_score?.toFixed(0) ?? "—"} / {report.formatting_score?.toFixed(0) ?? "—"}
              </div>
            </div>
          </div>

          {report.score_limitations.length > 0 ? (
            <div className="card">
              <strong>Score Limitations &amp; Transparency</strong>
              <ul className="muted" style={{ margin: "8px 0 0", paddingLeft: 18 }}>
                {report.score_limitations.map((lim, idx) => <li key={idx}>{lim}</li>)}
              </ul>
            </div>
          ) : null}

          <div className="card" style={{ display: "grid", gap: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ margin: 0 }}>Section-by-Section Findings ({report.audit_suggestions.length})</h3>
              <Link className="btn btn-primary" to="/suggestions">Review &amp; Decide Suggestions</Link>
            </div>
            {Object.entries(bySection).map(([section, items]) => (
              <div key={section} style={{ borderTop: "1px solid var(--border)", paddingTop: 12 }}>
                <h4 style={{ margin: "0 0 8px" }}>{section}</h4>
                <div style={{ display: "grid", gap: 8 }}>
                  {items.map((item) => (
                    <div key={item.id} style={{ background: "var(--bg)", padding: 12, borderRadius: 8 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                        <span className={`badge ${item.severity === "critical" ? "badge-error" : "badge-warn"}`}>
                          {item.severity} • {item.issue_category}
                        </span>
                        <span className="badge">Confidence: {Math.round(item.confidence_score * 100)}%</span>
                      </div>
                      <p style={{ margin: "8px 0 4px" }}>{item.explanation}</p>
                      <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>
                        <strong>Recommendation:</strong> {item.recommended_improvement}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
