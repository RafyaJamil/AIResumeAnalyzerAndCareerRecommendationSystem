import { useEffect, useState } from "react";
import { ArrowLeft, GraduationCap, Target } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, apiRequest } from "../../shared/api/client";
import type { CareerRoleDetailDTO, ResumeDTO } from "../../shared/types/api";

export function CareerDetailsPage() {
  const { roleId } = useParams<{ roleId: string }>();
  const navigate = useNavigate();
  const [role, setRole] = useState<CareerRoleDetailDTO | null>(null);
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!roleId) return;
    Promise.all([
      apiRequest<CareerRoleDetailDTO>(`/careers/roles/${roleId}`),
      apiRequest<ResumeDTO[]>("/resumes"),
    ])
      .then(([roleData, resumeList]) => {
        setRole(roleData);
        setResumes(resumeList);
        if (resumeList[0]) setSelectedResumeId(resumeList[0].id);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load career role details."));
  }, [roleId]);

  const handleAnalyzeGap = async () => {
    if (!roleId || !selectedResumeId) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest("/skill-gaps/analyze", {
        method: "POST",
        body: JSON.stringify({ resume_id: selectedResumeId, career_role_id: roleId }),
      });
      navigate("/skill-gaps");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Skill gap analysis failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleGeneratePlan = async () => {
    if (!roleId) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest("/learning-plans", {
        method: "POST",
        body: JSON.stringify({
          career_role_id: roleId,
          resume_id: selectedResumeId || null,
          hours_per_week: 10,
        }),
      });
      navigate("/learning-plans");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate learning plan.");
    } finally {
      setBusy(false);
    }
  };

  if (error) {
    return <div className="error-banner">{error}</div>;
  }

  if (!role) {
    return <p className="muted">Loading career role details...</p>;
  }

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <Link to="/careers" className="muted" style={{ display: "inline-flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
          <ArrowLeft size={15} /> Back to Career Recommendations
        </Link>
        <h1 style={{ margin: 0 }}>{role.title}</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          {role.career_category} • {role.seniority_level} level
        </p>
      </div>

      <div className="card" style={{ display: "grid", gap: 12 }}>
        <strong>Role Overview</strong>
        <p style={{ margin: 0 }}>{role.description}</p>
        {role.typical_responsibilities.length > 0 ? (
          <div>
            <div className="label">Typical Responsibilities</div>
            <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
              {role.typical_responsibilities.map((resp, i) => <li key={i}>{resp}</li>)}
            </ul>
          </div>
        ) : null}
      </div>

      <div className="card" style={{ display: "grid", gap: 12 }}>
        <strong>Required &amp; Preferred Skills ({role.required_skills.length})</strong>
        <div className="pill-list">
          {role.required_skills.map((sk) => (
            <span
              key={sk.skill_id}
              className={`badge ${sk.importance_level === "required" ? "badge-warn" : ""}`}
            >
              {sk.skill_name} ({sk.importance_level})
            </span>
          ))}
        </div>
      </div>

      <div className="card" style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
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
        <button type="button" className="btn btn-primary" disabled={busy || !selectedResumeId} onClick={() => void handleAnalyzeGap()}>
          <Target size={15} /> Analyze Skill Gap
        </button>
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void handleGeneratePlan()}>
          <GraduationCap size={15} /> Generate Learning Roadmap
        </button>
      </div>
    </div>
  );
}
