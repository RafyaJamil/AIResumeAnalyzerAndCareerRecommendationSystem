import { useEffect, useState, type FormEvent } from "react";
import { Target } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { CareerRoleDTO, ResumeDTO, SkillGapReportDTO } from "../../shared/types/api";

export function SkillGapsPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [roles, setRoles] = useState<CareerRoleDTO[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [report, setReport] = useState<SkillGapReportDTO | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<ResumeDTO[]>("/resumes"),
      apiRequest<CareerRoleDTO[]>("/careers/roles?limit=100"),
      apiRequest<SkillGapReportDTO[]>("/skill-gaps").catch(() => []),
    ])
      .then(([resumeList, roleList, reports]) => {
        setResumes(resumeList);
        setRoles(roleList);
        if (resumeList[0]) setSelectedResumeId(resumeList[0].id);
        if (roleList[0]) setSelectedRoleId(roleList[0].id);
        if (reports[0]) setReport(reports[0]);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load skill gap workspace."));
  }, []);

  const handleAnalyze = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedResumeId || !selectedRoleId) return;
    setError(null);
    setRunning(true);
    try {
      const data = await apiRequest<SkillGapReportDTO>("/skill-gaps/analyze", {
        method: "POST",
        body: JSON.stringify({ resume_id: selectedResumeId, career_role_id: selectedRoleId }),
      });
      setReport(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Skill gap analysis failed.");
    } finally {
      setRunning(false);
    }
  };

  const stronglyCount = ((report?.gap_summary.strongly_demonstrated as unknown[]) ?? []).length;
  const partialCount = report?.weak_skills.length ?? 0;
  const missingCount = report?.missing_skills.length ?? 0;
  const totalSkills = Math.max(stronglyCount + partialCount + missingCount, 1);

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Skill Gap Dashboard</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Evidence-based comparison of strongly demonstrated, partially demonstrated, and missing skills.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <form className="card" onSubmit={handleAnalyze} style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
        <div style={{ flex: "1 1 220px" }}>
          <label className="label" htmlFor="gap-resume">Resume</label>
          <select id="gap-resume" className="input" value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)}>
            {resumes.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
          </select>
        </div>
        <div style={{ flex: "1 1 220px" }}>
          <label className="label" htmlFor="gap-role">Target Career Role</label>
          <select id="gap-role" className="input" value={selectedRoleId} onChange={(e) => setSelectedRoleId(e.target.value)}>
            {roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
          </select>
        </div>
        <button className="btn btn-primary" type="submit" disabled={running || !selectedResumeId || !selectedRoleId}>
          <Target size={15} />
          <span>{running ? "Analyzing..." : "Analyze Skill Gaps"}</span>
        </button>
      </form>

      {!report ? (
        <EmptyState
          icon={<Target size={32} />}
          title="No skill gap report yet"
          description="Select a processed resume and target career role to compute evidence-based gaps."
        />
      ) : (
        <>
          <div className="grid-3">
            <div className="card">
              <div className="label">Readiness Score</div>
              <div className="stat-value">{report.readiness_score.toFixed(1)}%</div>
            </div>
            <div className="card">
              <div className="label">Skill Coverage</div>
              <div className="stat-value">
                {Number(report.gap_summary.skill_coverage_percentage ?? 0).toFixed(1)}%
              </div>
            </div>
            <div className="card">
              <div className="label">Estimated Learning Effort</div>
              <div className="stat-value">
                {Number(report.gap_summary.estimated_total_learning_hours ?? 0)} hrs
              </div>
            </div>
          </div>

          {/* Visual Stacked Distribution Bar */}
          <div className="card" style={{ display: "grid", gap: 10 }}>
            <strong>Skill Distribution for {String(report.gap_summary.career_title ?? "Target Career")}</strong>
            <div style={{ display: "flex", height: 18, borderRadius: 999, overflow: "hidden", border: "1px solid var(--border)" }}>
              <div style={{ width: `${(stronglyCount / totalSkills) * 100}%`, background: "#22c55e" }} title={`Strongly demonstrated: ${stronglyCount}`} />
              <div style={{ width: `${(partialCount / totalSkills) * 100}%`, background: "#f59e0b" }} title={`Partially demonstrated: ${partialCount}`} />
              <div style={{ width: `${(missingCount / totalSkills) * 100}%`, background: "#ef4444" }} title={`Missing: ${missingCount}`} />
            </div>
            <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: "0.85rem" }}>
              <span className="badge badge-ok">Strongly Demonstrated: {stronglyCount}</span>
              <span className="badge badge-warn">Partially Demonstrated: {partialCount}</span>
              <span className="badge badge-error">Missing: {missingCount}</span>
            </div>
            {report.gap_summary.proficiency_disclaimer ? (
              <p className="muted" style={{ margin: 0, fontSize: "0.83rem" }}>
                {String(report.gap_summary.proficiency_disclaimer)}
              </p>
            ) : null}
          </div>

          <div className="grid-2">
            <div className="card" style={{ display: "grid", gap: 10 }}>
              <strong>Existing &amp; Partial Skills</strong>
              {report.existing_skills.map((s, idx) => (
                <div key={idx} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span>{String(s.skill_name)}</span>
                  <span className={`badge ${s.classification === "strongly_demonstrated" ? "badge-ok" : "badge-warn"}`}>
                    {Math.round(Number(s.estimated_proficiency ?? 0) * 100)}% est.
                  </span>
                </div>
              ))}
            </div>

            <div className="card" style={{ display: "grid", gap: 10 }}>
              <strong>Prioritized Missing Skills</strong>
              {report.missing_skills.length === 0 ? (
                <p className="muted" style={{ margin: 0 }}>No missing skills detected!</p>
              ) : (
                report.missing_skills.map((m, idx) => (
                  <div key={idx} style={{ background: "var(--bg)", padding: 10, borderRadius: 8 }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <strong>#{String(m.priority_rank)} {String(m.skill_name)}</strong>
                      <span className="badge badge-error">{String(m.importance)} • {String(m.estimated_hours)}h</span>
                    </div>
                    <p className="muted" style={{ margin: "6px 0 0", fontSize: "0.85rem" }}>
                      {String(m.why_it_matters)}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
