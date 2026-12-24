import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, ExternalLink, GraduationCap, RefreshCw } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { CareerRoleDTO, LearningPlanDTO, ResumeDTO } from "../../shared/types/api";

const HOUR_PRESETS = [5, 10, 15];

export function LearningPlansPage() {
  const [plans, setPlans] = useState<LearningPlanDTO[]>([]);
  const [roles, setRoles] = useState<CareerRoleDTO[]>([]);
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [careerRoleId, setCareerRoleId] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [hoursPerWeek, setHoursPerWeek] = useState(10);
  const [knowledgeLevel, setKnowledgeLevel] = useState("intermediate");
  const [preference, setPreference] = useState("balanced");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [togglingId, setTogglingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPlans = useCallback(async () => {
    const data = await apiRequest<LearningPlanDTO[]>("/learning-plans");
    setPlans(data);
  }, []);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      setError(null);
      try {
        const [planList, roleList, resumeList] = await Promise.all([
          apiRequest<LearningPlanDTO[]>("/learning-plans"),
          apiRequest<CareerRoleDTO[]>("/careers/roles?limit=100"),
          apiRequest<ResumeDTO[]>("/resumes"),
        ]);
        setPlans(planList);
        setRoles(roleList);
        setResumes(resumeList);
        if (roleList[0]) setCareerRoleId(roleList[0].id);
        const readyResume = resumeList.find((r) => r.processing_status === "ready");
        if (readyResume) setResumeId(readyResume.id);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load learning roadmaps.");
      } finally {
        setLoading(false);
      }
    };
    void init();
  }, []);

  const handleGenerate = async (event: FormEvent) => {
    event.preventDefault();
    if (!careerRoleId) return;
    setError(null);
    setGenerating(true);
    try {
      const created = await apiRequest<LearningPlanDTO>("/learning-plans", {
        method: "POST",
        body: JSON.stringify({
          career_role_id: careerRoleId,
          resume_id: resumeId || null,
          hours_per_week: hoursPerWeek,
          knowledge_level: knowledgeLevel,
          learning_preference: preference,
        }),
      });
      setPlans((prev) => [created, ...prev]);
      await loadPlans();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Roadmap generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleMilestone = async (planId: string, milestoneId: string, currentStatus: string) => {
    const nextStatus = currentStatus === "completed" ? "in_progress" : "completed";
    setError(null);
    setTogglingId(milestoneId);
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
    } finally {
      setTogglingId(null);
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

  if (loading) {
    return <p className="muted">Loading your personalized learning roadmaps...</p>;
  }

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
              {resumes.map((r) => (
                <option key={r.id} value={r.id} disabled={r.processing_status !== "ready"}>
                  {r.title} ({r.processing_status})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="lp-hours">Weekly Study Hours</label>
            <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
              {HOUR_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className={`btn ${hoursPerWeek === preset ? "btn-primary" : "btn-secondary"}`}
                  style={{ padding: "8px 10px" }}
                  onClick={() => setHoursPerWeek(preset)}
                >
                  {preset}h
                </button>
              ))}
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

              {plan.roadmap.summary ? (
                <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>{plan.roadmap.summary}</p>
              ) : null}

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
                  <div style={{ display: "grid", gap: 8 }}>
                    {phase.milestones.map((ms) => (
                      <div key={`${phase.phase_number}-${ms.week_number}`} className="subcard">
                        <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                          <strong>Week {ms.week_number}: {ms.title}</strong>
                          <span className="badge">{ms.estimated_hours}h</span>
                        </div>
                        {ms.practical_assignments?.length > 0 ? (
                          <div className="muted" style={{ fontSize: "0.84rem", marginTop: 6 }}>
                            <strong>Objective / Assignment:</strong> {ms.practical_assignments.join("; ")}
                          </div>
                        ) : null}
                        {ms.assessment_checkpoint ? (
                          <div className="muted" style={{ fontSize: "0.83rem", marginTop: 4 }}>
                            <strong>Checkpoint:</strong> {ms.assessment_checkpoint}
                          </div>
                        ) : null}
                        {ms.recommended_resources.length > 0 ? (
                          <div className="pill-list" style={{ marginTop: 8 }}>
                            {ms.recommended_resources.map((res) => (
                              <a key={res.url} href={res.url} target="_blank" rel="noreferrer" className="badge badge-link">
                                <ExternalLink size={12} /> {res.title} ({res.provider})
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
                  const st =
                    plan.progress_summary?.milestone_statuses?.[m.id] ??
                    plan.progress_summary?.skill_completion_status[firstSkill] ??
                    "not_started";
                  const isDone = st === "completed";
                  return (
                    <div key={m.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                      <span style={{ fontSize: "0.9rem" }}>{m.title}</span>
                      <button
                        type="button"
                        className={`btn ${isDone ? "btn-primary" : "btn-secondary"}`}
                        disabled={togglingId === m.id}
                        onClick={() => void handleToggleMilestone(plan.id, m.id, st)}
                      >
                        <CheckCircle2 size={15} />
                        <span>{togglingId === m.id ? "Saving..." : isDone ? "Completed" : "Mark Complete"}</span>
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
