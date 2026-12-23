import { useEffect, useState, type FormEvent } from "react";
import { Briefcase, Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type {
  CareerRecommendationItemDTO,
  CareerRecommendationSavedDTO,
  CareerRoleDTO,
  ResumeDTO,
} from "../../shared/types/api";

export function CareersPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [interests, setInterests] = useState("");
  const [goals, setGoals] = useState("");
  const [items, setItems] = useState<CareerRecommendationItemDTO[]>([]);
  const [rolesById, setRolesById] = useState<Record<string, CareerRoleDTO>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<ResumeDTO[]>("/resumes"),
      apiRequest<CareerRoleDTO[]>("/careers/roles?limit=100").catch(() => []),
    ])
      .then(async ([resumeList, roleList]) => {
        setResumes(resumeList);
        const map: Record<string, CareerRoleDTO> = {};
        for (const r of roleList) map[r.id] = r;
        setRolesById(map);

        if (resumeList[0]) {
          setSelectedResumeId(resumeList[0].id);
          const saved = await apiRequest<CareerRecommendationSavedDTO[]>(
            `/careers/recommendations/${resumeList[0].id}`,
          ).catch(() => []);
          if (saved.length > 0) {
            setItems(
              saved.map((s) => ({
                career_role_id: s.career_role_id,
                career_slug: map[s.career_role_id]?.slug ?? "",
                career_title: map[s.career_role_id]?.title ?? "Career Role",
                career_category: map[s.career_role_id]?.career_category ?? "",
                onet_code: null,
                esco_uri: null,
                match_percentage: s.match_score,
                matching_skills: (s.score_breakdown.matching_skills as string[]) ?? [],
                missing_skills: (s.score_breakdown.missing_skills as string[]) ?? [],
                relevant_projects: (s.score_breakdown.relevant_projects as string[]) ?? [],
                why_this_career_suits_you: s.explanation ?? "",
                possible_challenges: (s.score_breakdown.possible_challenges as string[]) ?? [],
                recommended_next_steps: (s.score_breakdown.recommended_next_steps as string[]) ?? [],
                score_breakdown: {},
              })),
            );
          }
        }
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load career data."));
  }, []);

  const handleGenerate = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedResumeId) return;
    setError(null);
    setLoading(true);
    try {
      const data = await apiRequest<CareerRecommendationItemDTO[]>("/careers/recommendations", {
        method: "POST",
        body: JSON.stringify({
          resume_id: selectedResumeId,
          user_interests: interests.split(",").map((s) => s.trim()).filter(Boolean),
          preferred_career_goals: goals.split(",").map((s) => s.trim()).filter(Boolean),
          top_k: 6,
        }),
      });
      setItems(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate recommendations.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Career Path Recommendations</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Hybrid TF-IDF, semantic embeddings, cross-encoder reranking, and ESCO/O*NET skill matching.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <form className="card" onSubmit={handleGenerate} style={{ display: "grid", gap: 14 }}>
        <div className="grid-3">
          <div>
            <label className="label" htmlFor="career-resume">Resume</label>
            <select
              id="career-resume"
              className="input"
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
            >
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>{r.title}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="career-interests">Interests (comma-separated)</label>
            <input
              id="career-interests"
              className="input"
              placeholder="e.g. Agentic AI, Distributed Systems"
              value={interests}
              onChange={(e) => setInterests(e.target.value)}
            />
          </div>
          <div>
            <label className="label" htmlFor="career-goals">Preferred Goals (Optional)</label>
            <input
              id="career-goals"
              className="input"
              placeholder="e.g. AI Engineer"
              value={goals}
              onChange={(e) => setGoals(e.target.value)}
            />
          </div>
        </div>
        <div>
          <button className="btn btn-primary" type="submit" disabled={loading || !selectedResumeId}>
            <Compass size={16} />
            <span>{loading ? "Discovering Careers..." : "Generate Career Recommendations"}</span>
          </button>
        </div>
      </form>

      {items.length === 0 ? (
        <EmptyState
          icon={<Briefcase size={32} />}
          title="No career recommendations generated yet"
          description="Select a processed resume and click 'Generate Career Recommendations' to see ranked matches."
        />
      ) : (
        <div style={{ display: "grid", gap: 14 }}>
          {items.map((rec) => (
            <div key={rec.career_slug || rec.career_role_id} className="card" style={{ display: "grid", gap: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <h3 style={{ margin: 0 }}>{rec.career_title}</h3>
                  <span className="muted" style={{ fontSize: "0.85rem" }}>
                    {rec.career_category || rolesById[rec.career_role_id ?? ""]?.career_category}
                    {rec.onet_code ? ` • O*NET ${rec.onet_code}` : ""}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <span className="badge badge-ok">{rec.match_percentage.toFixed(1)}% match</span>
                  {rec.career_role_id ? (
                    <Link className="btn btn-secondary" to={`/careers/${rec.career_role_id}`}>
                      View Details
                    </Link>
                  ) : null}
                </div>
              </div>

              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${rec.match_percentage}%` }} />
              </div>

              <p style={{ margin: 0 }}>{rec.why_this_career_suits_you}</p>

              <div className="grid-2">
                <div>
                  <div className="label">Matching Skills</div>
                  <div className="pill-list">
                    {rec.matching_skills.map((s) => (
                      <span key={s} className="badge badge-ok">{s}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="label">Missing Skills</div>
                  <div className="pill-list">
                    {rec.missing_skills.length > 0 ? (
                      rec.missing_skills.map((s) => (
                        <span key={s} className="badge badge-error">{s}</span>
                      ))
                    ) : <span className="badge badge-ok">None!</span>}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
