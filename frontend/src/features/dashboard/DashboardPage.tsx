import { useEffect, useState } from "react";
import { Briefcase, FileSearch, FileText, GraduationCap, Target } from "lucide-react";
import { Link } from "react-router-dom";
import { ApiError, apiRequest } from "../../shared/api/client";
import type {
  CareerRecommendationSavedDTO,
  CareerRoleDTO,
  LearningPlanDTO,
  ResumeDTO,
  ResumeEvaluationDTO,
  SkillGapReportDTO,
} from "../../shared/types/api";

export function DashboardPage() {
  const [latestResume, setLatestResume] = useState<ResumeDTO | null>(null);
  const [analysis, setAnalysis] = useState<ResumeEvaluationDTO | null>(null);
  const [recommendations, setRecommendations] = useState<CareerRecommendationSavedDTO[]>([]);
  const [rolesById, setRolesById] = useState<Record<string, CareerRoleDTO>>({});
  const [latestGap, setLatestGap] = useState<SkillGapReportDTO | null>(null);
  const [latestPlan, setLatestPlan] = useState<LearningPlanDTO | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const [resumes, roles, gaps, plans] = await Promise.all([
          apiRequest<ResumeDTO[]>("/resumes?limit=5"),
          apiRequest<CareerRoleDTO[]>("/careers/roles?limit=100").catch(() => []),
          apiRequest<SkillGapReportDTO[]>("/skill-gaps").catch(() => []),
          apiRequest<LearningPlanDTO[]>("/learning-plans").catch(() => []),
        ]);

        const roleMap: Record<string, CareerRoleDTO> = {};
        for (const r of roles) roleMap[r.id] = r;
        setRolesById(roleMap);

        const topResume = resumes[0] ?? null;
        setLatestResume(topResume);
        setLatestGap(gaps[0] ?? null);
        setLatestPlan(plans[0] ?? null);

        if (topResume) {
          const [evalData, recData] = await Promise.all([
            apiRequest<ResumeEvaluationDTO>(`/analysis/resumes/${topResume.id}`).catch(() => null),
            apiRequest<CareerRecommendationSavedDTO[]>(`/careers/recommendations/${topResume.id}`).catch(() => []),
          ]);
          setAnalysis(evalData);
          setRecommendations(recData);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load dashboard data.");
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  if (loading) {
    return <p className="muted">Loading your career intelligence workspace...</p>;
  }

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Career Intelligence Dashboard</h1>
          <p className="muted" style={{ marginTop: 6 }}>
            Live overview of your resume, audit score, career matches, skill gaps, and roadmap progress.
          </p>
        </div>
        <Link className="btn btn-primary" to="/resumes">
          <FileText size={16} /> Upload / Process Resume
        </Link>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <div className="grid-3">
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <FileText size={18} className="brand-icon" />
            <strong>Latest Resume</strong>
          </div>
          {latestResume ? (
            <>
              <div style={{ fontWeight: 600 }}>{latestResume.title}</div>
              <div className="muted" style={{ fontSize: "0.85rem", marginTop: 4 }}>
                {latestResume.original_filename} • Status: <span className="badge">{latestResume.processing_status}</span>
              </div>
            </>
          ) : (
            <div className="muted">No resume uploaded yet. <Link to="/resumes" className="link-accent">Upload now</Link></div>
          )}
        </div>

        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <FileSearch size={18} className="brand-icon" />
            <strong>Resume Audit Score</strong>
          </div>
          {analysis?.overall_score != null ? (
            <>
              <div className="stat-value">{analysis.overall_score.toFixed(1)} / 100</div>
              <div className="muted" style={{ fontSize: "0.85rem" }}>
                {analysis.audit_suggestions.length} actionable suggestions
              </div>
            </>
          ) : (
            <div className="muted">Not audited yet. <Link to="/analysis" className="link-accent">Run audit</Link></div>
          )}
        </div>

        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <GraduationCap size={18} className="brand-icon" />
            <strong>Learning Roadmap Progress</strong>
          </div>
          {latestPlan?.progress_summary ? (
            <>
              <div className="stat-value">{latestPlan.progress_summary.progress_percentage}%</div>
              <div className="progress-track" style={{ marginTop: 8 }}>
                <div
                  className="progress-fill"
                  style={{ width: `${latestPlan.progress_summary.progress_percentage}%` }}
                />
              </div>
              <div className="muted" style={{ fontSize: "0.82rem", marginTop: 6 }}>
                {latestPlan.progress_summary.completed_milestones} / {latestPlan.progress_summary.total_milestones} milestones completed
              </div>
            </>
          ) : (
            <div className="muted">No roadmap yet. <Link to="/learning-plans" className="link-accent">Create roadmap</Link></div>
          )}
        </div>
      </div>

      <div className="grid-2">
        <div className="card" style={{ display: "grid", gap: 10 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <strong>Identified Strengths &amp; Key Issues</strong>
            <Link to="/suggestions" className="link-accent" style={{ fontSize: "0.85rem" }}>Review suggestions</Link>
          </div>
          {analysis ? (
            <>
              <div>
                <div className="label">Strengths</div>
                {analysis.strengths.length > 0 ? (
                  <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                    {analysis.strengths.slice(0, 3).map((s, idx) => <li key={idx}>{s}</li>)}
                  </ul>
                ) : <p className="muted" style={{ margin: 0 }}>No strengths recorded.</p>}
              </div>
              <div>
                <div className="label">Important Issues</div>
                {analysis.weaknesses.length > 0 ? (
                  <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                    {analysis.weaknesses.slice(0, 3).map((w, idx) => <li key={idx}>{w}</li>)}
                  </ul>
                ) : <p className="muted" style={{ margin: 0 }}>No issues flagged.</p>}
              </div>
            </>
          ) : (
            <p className="muted" style={{ margin: 0 }}>Run the Resume Audit Agent to populate strengths and issues.</p>
          )}
        </div>

        <div className="card" style={{ display: "grid", gap: 10 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Briefcase size={17} className="brand-icon" />
              <strong>Top Career Recommendations</strong>
            </div>
            <Link to="/careers" className="link-accent" style={{ fontSize: "0.85rem" }}>Explore all</Link>
          </div>
          {recommendations.length > 0 ? (
            <div style={{ display: "grid", gap: 8 }}>
              {recommendations.slice(0, 3).map((rec) => (
                <div key={rec.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <Link to={`/careers/${rec.career_role_id}`} className="link-accent">
                    {rolesById[rec.career_role_id]?.title ?? "Career Role"}
                  </Link>
                  <span className="badge badge-ok">{rec.match_score.toFixed(1)}% match</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted" style={{ margin: 0 }}>Generate career recommendations from your processed resume.</p>
          )}
        </div>
      </div>

      <div className="card" style={{ display: "grid", gap: 10 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Target size={17} className="brand-icon" />
            <strong>Latest Skill Gap Summary</strong>
          </div>
          <Link to="/skill-gaps" className="link-accent" style={{ fontSize: "0.85rem" }}>Open Skill Gap Dashboard</Link>
        </div>
        {latestGap ? (
          <div style={{ display: "flex", gap: 18, flexWrap: "wrap", alignItems: "center" }}>
            <span className="badge badge-ok">Readiness: {latestGap.readiness_score.toFixed(1)}%</span>
            <span className="badge">Existing: {latestGap.existing_skills.length}</span>
            <span className="badge badge-warn">Partial: {latestGap.weak_skills.length}</span>
            <span className="badge badge-error">Missing: {latestGap.missing_skills.length}</span>
          </div>
        ) : (
          <p className="muted" style={{ margin: 0 }}>Run a skill gap analysis against a target career role.</p>
        )}
      </div>
    </div>
  );
}
