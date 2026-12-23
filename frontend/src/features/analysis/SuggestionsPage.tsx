import { useCallback, useEffect, useState } from "react";
import { Check, Edit3, RefreshCw, Sparkles, X } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { AuditSuggestionDTO, ResumeDTO, ResumeEvaluationDTO } from "../../shared/types/api";

export function SuggestionsPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [suggestions, setSuggestions] = useState<AuditSuggestionDTO[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadSuggestions = useCallback(async (resumeId: string) => {
    if (!resumeId) return;
    try {
      const data = await apiRequest<ResumeEvaluationDTO>(`/analysis/resumes/${resumeId}`);
      setSuggestions(data.audit_suggestions);
    } catch {
      setSuggestions([]);
    }
  }, []);

  useEffect(() => {
    apiRequest<ResumeDTO[]>("/resumes")
      .then((list) => {
        setResumes(list);
        if (list[0]) {
          setSelectedResumeId(list[0].id);
          void loadSuggestions(list[0].id);
        }
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load resumes."));
  }, [loadSuggestions]);

  const handleDecision = async (
    suggestionId: string,
    action: "accept" | "reject" | "edit" | "request_another_version",
    editedText?: string,
  ) => {
    setError(null);
    setBusyId(suggestionId);
    try {
      const updated = await apiRequest<AuditSuggestionDTO>(`/analysis/suggestions/${suggestionId}/decision`, {
        method: "PATCH",
        body: JSON.stringify({ action, edited_text: editedText }),
      });
      setSuggestions((prev) => prev.map((s) => (s.id === suggestionId ? updated : s)));
      if (action === "edit") {
        setEditingId(null);
        setEditDraft("");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save decision.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Resume Improvement Suggestions (HITL)</h1>
          <p className="muted" style={{ marginTop: 6 }}>
            Accept, reject, edit, or request an alternative rewrite. Your original resume file is never altered automatically.
          </p>
        </div>
        <select
          className="input"
          style={{ width: 240 }}
          value={selectedResumeId}
          onChange={(e) => {
            setSelectedResumeId(e.target.value);
            void loadSuggestions(e.target.value);
          }}
        >
          {resumes.map((r) => (
            <option key={r.id} value={r.id}>{r.title}</option>
          ))}
        </select>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      {suggestions.length === 0 ? (
        <EmptyState
          icon={<Sparkles size={32} />}
          title="No audit suggestions available"
          description="Run the Resume Audit Agent on the Analysis Report page first to review personalized rewrites."
        />
      ) : (
        <div style={{ display: "grid", gap: 14 }}>
          {suggestions.map((s) => (
            <div key={s.id} className="card" style={{ display: "grid", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                <div style={{ display: "flex", gap: 8 }}>
                  <span className="badge">{s.section_name}</span>
                  <span className={`badge ${s.severity === "critical" ? "badge-error" : "badge-warn"}`}>
                    {s.severity}
                  </span>
                  <span className="badge">v{s.rewrite_version}</span>
                </div>
                <span className={`badge ${s.decision_status === "accepted" ? "badge-ok" : s.decision_status === "rejected" ? "badge-error" : ""}`}>
                  Decision: {s.decision_status}
                </span>
              </div>

              <div style={{ fontSize: "0.88rem" }}>
                <strong>Original:</strong> <span className="muted">{s.original_text}</span>
              </div>
              <div style={{ fontSize: "0.92rem" }}>
                <strong>Why it matters:</strong> {s.explanation}
              </div>
              <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, fontSize: "0.9rem" }}>
                <strong>Suggested Rewrite:</strong>{" "}
                {s.user_edited_text ?? s.suggested_rewrite}
              </div>

              {editingId === s.id ? (
                <div style={{ display: "grid", gap: 8 }}>
                  <textarea
                    className="input"
                    rows={3}
                    value={editDraft}
                    onChange={(e) => setEditDraft(e.target.value)}
                  />
                  <div style={{ display: "flex", gap: 8 }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={busyId === s.id || !editDraft.trim()}
                      onClick={() => void handleDecision(s.id, "edit", editDraft)}
                    >
                      Save Edited Version
                    </button>
                    <button type="button" className="btn btn-secondary" onClick={() => setEditingId(null)}>
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={busyId === s.id}
                    onClick={() => void handleDecision(s.id, "accept")}
                  >
                    <Check size={15} /> Accept
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={busyId === s.id}
                    onClick={() => void handleDecision(s.id, "reject")}
                  >
                    <X size={15} /> Reject
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setEditingId(s.id);
                      setEditDraft(s.user_edited_text ?? s.suggested_rewrite);
                    }}
                  >
                    <Edit3 size={15} /> Edit
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={busyId === s.id}
                    onClick={() => void handleDecision(s.id, "request_another_version")}
                  >
                    <RefreshCw size={15} /> Request Another Version
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
