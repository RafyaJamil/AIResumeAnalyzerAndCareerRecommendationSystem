import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, GraduationCap, RefreshCw } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { CareerRoleDTO, LearningPlanDTO, ResumeDTO } from "../../shared/types/api";

export function LearningPlansPage() {
  const [plans, setPlans] = useState<LearningPlanDTO[]>([]);
  const [roles, setRoles] = useState<CareerRoleDTO[]>([]);
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [careerRoleId, setCareerRoleId] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [hoursPerWeek, setHoursPerWeek] = useState(10);
  const [knowledgeLevel, setKnowledgeLevel] = useState("intermediate");
  const [preference, setPreference] = useState("balanced");
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPlans = useCallback(async () => {
    const data = await apiRequest<LearningPlanDTO[]>("/learning-plans");
    setPlans(data);
  }, []);

  useEffect(() => {
    Promise.all([
      loadPlans().catch(() => undefined),
      apiRequest<CareerRoleDTO[]>("/careers/roles?limit=100").catch(() => []),
      apiRequest<ResumeDTO[]>("/resumes").catch(() => []),
    ])
      .then(([, roleList, resumeList]) => {
        setRoles(roleList);
        setResumes(resumeList);
        if (roleList[0]) setCareerRoleId(roleList[0].id);
        if (resumeList[0]) setResumeId(resumeList[0].id);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to initialize roadmaps."));
  }, [loadPlans]);

  const handleGenerate = async (event: FormEvent) => {
    event.preventDefault();
    if (!careerRoleId) return;
    setError(null);
    setGenerating(true);
    try {
      await apiRequest<LearningPlanDTO>("/learning-plans", {
        method: "POST",
        body: JSON.stringify({
          career_role_id: careerRoleId,
          resume_id: resumeId || null,
          hours_per_week: hoursPerWeek,
          knowledge_level: knowledgeLevel,
          learning_preference: preference,
        }),
      });
      await loadPlans();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Roadmap generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleMilestone = async (planId: string, milestoneId: string, currentStatus: string) => {
    const nextStatus = currentStatus === "completed" ? "in_progress" : "completed";
    try {
      await apiRequest(`/learning-plans/${planId}/milestones/${milestoneId}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: nextStatus,
          progress_percent: nextStatus === "completed" ? 100 : 50,
        }),
      });
      await loadPlans();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update milestone progress.");
    }
  };

  const handleRegenerate = async (planId: string) => {
    setError(null);
    setGenerating(true);
    try {
      await apiRequest<LearningPlanDTO>(`/learning-plans/${planId}/regenerate`, {
        method: "POST",
        body: JSON.stringify({
          hours_per_week: hoursPerWeek,
          knowledge_level: knowledgeLevel,
          learning_preference: preference,
        }),
      });
      await loadPlans();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Regeneration failed.");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Personalized Learning Roadmap</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Prerequisite-ordered weekly study plans skipping mastered skills and linking curated resources.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <form className="card" onSubmit={handleGenerate} style={{ display: "grid", gap: 14 }}>
        <div className="grid-3">
          <div>
            <label className="label" htmlFor="lp-role">Target Career</label>
            <select id="lp-role" className="input" value={careerRoleId} onChange={(e) => setCareerRoleId(e.target.value)}>
              {roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="lp-resume">Resume Context</label>
            <select id="lp-resume" className="input" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
              <option value="">No resume (role baseline)</option>
              {resumes.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="lp-hours">Weekly Study Hours</label>
            <input
              id="lp-hours"
              className="input"
              type="number"
              min={1}
              max={60}
              value={hoursPerWeek}
              onChange={(e) => setHoursPerWeek(Number(e.target.value))}
            />
          </div>
        </div>
        <div className="grid-2">
          <div>
            <label className="label" htmlFor="lp-level">Knowledge Level</label>
            <select id="lp-level" className="input" value={knowledgeLevel} onChange={(e) => setKnowledgeLevel(e.target.value)}>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>
          <div>
            <label className="label" htmlFor="lp-pref">Learning Style</label>
            <select id="lp-pref" className="input" value={preference} onChange={(e) => setPreference(e.target.value)}>
              <option value="balanced">Balanced</option>
              <option value="hands_on">Hands-on Projects</option>
              <option value="reading">Docs &amp; Reading</option>
            </select>
          </div>
        </div>
        <div>
          <button className="btn btn-primary" type="submit" disabled={generating || !careerRoleId}>
            <GraduationCap size={16} />
            <span>{generating ? "Generating Roadmap..." : "Generate Personalized Roadmap"}</span>
          </button>
        </div>
      </form>

      {plans.length === 0 ? (
        <EmptyState
          icon={<GraduationCap size={32} />}
          title="No learning plans created yet"
          description="Choose your target career and weekly study availability above to generate a personalized roadmap."
        />
      ) : (
        <div style={{ display: "grid", gap: 16 }}>
          {plans.map((plan) => (
            <div key={plan.id} className="card" style={{ display: "grid", gap: 14 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <h3 style={{ margin: 0 }}>{plan.title}</h3>
                  <span className="muted" style={{ fontSize: "0.86rem" }}>
                    {plan.estimated_total_weeks} weeks • {plan.hours_per_week} hrs/week
                  </span>
                </div>
                <button type="button" className="btn btn-secondary" disabled={generating} onClick={() => void handleRegenerate(plan.id)}>
                  <RefreshCw size={15} /> Regenerate with Current Preferences
                </button>
              </div>

              {plan.progress_summary ? (
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.86rem", marginBottom: 6 }}>
                    <span>Progress: {plan.progress_summary.completed_milestones}/{plan.progress_summary.total_milestones} milestones</span>
                    <span>{plan.progress_summary.progress_percentage}%</span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${plan.progress_summary.progress_percentage}%` }} />
                  </div>
                </div>
              ) : null}

              {plan.roadmap.phases?.map((phase) => (
                <div key={phase.phase_number} style={{ borderTop: "1px solid var(--border)", paddingTop: 12 }}>
                  <h4 style={{ margin: "0 0 4px" }}>{phase.title}</h4>
                  <p className="muted" style={{ margin: "0 0 8px", fontSize: "0.88rem" }}>
                    {phase.why_phase_included}
                  </p>
                  <div className="muted" style={{ fontSize: "0.85rem", marginBottom: 8 }}>
                    <strong>Portfolio Project:</strong> {phase.portfolio_project}
                  </div>
                  <div style={{ display: "grid", gap: 6 }}>
                    {phase.milestones.map((ms) => (
                      <div key={`${phase.phase_number}-${ms.week_number}`} style={{ background: "var(--bg)", padding: 10, borderRadius: 8 }}>
                        <strong>Week {ms.week_number}: {ms.title}</strong> ({ms.estimated_hours}h)
                        {ms.recommended_resources.length > 0 ? (
                          <div className="pill-list" style={{ marginTop: 6 }}>
                            {ms.recommended_resources.map((res) => (
                              <a key={res.url} href={res.url} target="_blank" rel="noreferrer" className="badge" style={{ color: "#a5b4fc" }}>
                                {res.title} ({res.provider})
                              </a>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    ))}
                  </div>
                </div>
              ))}

              <div style={{ borderTop: "1px solid var(--border)", paddingTop: 12, display: "grid", gap: 8 }}>
                <strong>Milestone Checklist</strong>
                {plan.milestones.map((m) => {
                  const firstSkill = m.target_skills[0] ?? "";
                  const st = plan.progress_summary?.skill_completion_status[firstSkill] ?? "not_started";
                  return (
                    <div key={m.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                      <span style={{ fontSize: "0.9rem" }}>{m.title}</span>
                      <button
                        type="button"
                        className={`btn ${st === "completed" ? "btn-primary" : "btn-secondary"}`}
                        onClick={() => void handleToggleMilestone(plan.id, m.id, st)}
                      >
                        <CheckCircle2 size={15} />
                        <span>{st === "completed" ? "Completed" : "Mark Complete"}</span>
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
