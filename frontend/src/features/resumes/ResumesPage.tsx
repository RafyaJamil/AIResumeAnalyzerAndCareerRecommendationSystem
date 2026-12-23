import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Cpu, FileText, Trash2, UploadCloud } from "lucide-react";
import { Link } from "react-router-dom";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { ResumeDTO, ResumeProfileDetailDTO, ResumeUploadAcceptedDTO } from "../../shared/types/api";

export function ResumesPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [title, setTitle] = useState("");
  const [roleHint, setRoleHint] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [activeProfile, setActiveProfile] = useState<ResumeProfileDetailDTO | null>(null);

  const loadResumes = useCallback(async () => {
    try {
      const data = await apiRequest<ResumeDTO[]>("/resumes");
      setResumes(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load resumes.");
    }
  }, []);

  useEffect(() => {
    void loadResumes();
  }, [loadResumes]);

  const handleUpload = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) return;
    setError(null);
    setStatusMsg(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("title", title);
      if (roleHint.trim()) formData.append("target_role_hint", roleHint.trim());
      formData.append("file", file);
      const uploaded = await apiRequest<ResumeUploadAcceptedDTO>("/resumes", {
        method: "POST",
        body: formData,
      });
      setTitle("");
      setRoleHint("");
      setFile(null);
      setStatusMsg(`Uploaded resume (${uploaded.status}). Click "Extract & Parse" to run the NLP pipeline.`);
      await loadResumes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Resume upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleProcess = async (resumeId: string) => {
    setError(null);
    setStatusMsg(null);
    setProcessingId(resumeId);
    try {
      const profile = await apiRequest<ResumeProfileDetailDTO>(`/resumes/${resumeId}/process`, {
        method: "POST",
      });
      setActiveProfile(profile);
      setStatusMsg(`Extracted ${profile.skills.length} normalized skills and stored ${profile.embeddings_stored} pgvector chunks.`);
      await loadResumes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Resume extraction failed.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleViewProfile = async (resumeId: string) => {
    setError(null);
    try {
      const profile = await apiRequest<ResumeProfileDetailDTO>(`/resumes/${resumeId}/profile`);
      setActiveProfile(profile);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Profile not extracted yet.");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiRequest<void>(`/resumes/${id}`, { method: "DELETE" });
      if (activeProfile?.resume_id === id) setActiveProfile(null);
      await loadResumes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to delete resume.");
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Resume Upload &amp; Extraction</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Upload PDF, DOCX, or TXT resumes, then run the 10-stage NLP + skill extraction pipeline.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}
      {statusMsg ? <div className="badge badge-ok" style={{ padding: "10px 14px", borderRadius: 8 }}>{statusMsg}</div> : null}

      <form className="card" onSubmit={handleUpload} style={{ display: "grid", gap: 14 }}>
        <div className="grid-2">
          <div>
            <label className="label" htmlFor="resume-title">Resume Title</label>
            <input
              id="resume-title"
              className="input"
              required
              placeholder="e.g. Senior AI Engineer 2026"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label className="label" htmlFor="role-hint">Target Role (Optional)</label>
            <input
              id="role-hint"
              className="input"
              placeholder="e.g. AI Engineer"
              value={roleHint}
              onChange={(e) => setRoleHint(e.target.value)}
            />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="resume-file">File (PDF, DOCX, TXT — max 10 MB)</label>
          <input
            id="resume-file"
            className="input"
            type="file"
            required
            accept=".pdf,.docx,.txt"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
        <div>
          <button className="btn btn-primary" type="submit" disabled={uploading || !file}>
            <UploadCloud size={16} />
            <span>{uploading ? "Uploading..." : "Upload Resume"}</span>
          </button>
        </div>
      </form>

      {resumes.length === 0 ? (
        <EmptyState
          icon={<FileText size={32} />}
          title="No resumes uploaded yet"
          description="Upload a resume above to persist it in PostgreSQL and extract skills."
        />
      ) : (
        <div style={{ display: "grid", gap: 12 }}>
          {resumes.map((resume) => (
            <div key={resume.id} className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
              <div>
                <strong>{resume.title}</strong>
                <div className="muted" style={{ fontSize: "0.86rem", marginTop: 4 }}>
                  {resume.original_filename} • {resume.target_role_hint ?? "No target role"} •{" "}
                  <span className={`badge ${resume.processing_status === "ready" ? "badge-ok" : ""}`}>
                    {resume.processing_status}
                  </span>
                </div>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={processingId === resume.id}
                  onClick={() => void handleProcess(resume.id)}
                >
                  <Cpu size={15} />
                  <span>{processingId === resume.id ? "Processing..." : "Extract & Parse"}</span>
                </button>
                {resume.processing_status === "ready" ? (
                  <>
                    <button type="button" className="btn btn-secondary" onClick={() => void handleViewProfile(resume.id)}>
                      View Profile
                    </button>
                    <Link className="btn btn-secondary" to="/analysis">Audit</Link>
                  </>
                ) : null}
                <button type="button" className="btn btn-secondary" onClick={() => void handleDelete(resume.id)}>
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeProfile ? (
        <div className="card" style={{ display: "grid", gap: 14 }}>
          <h3 style={{ margin: 0 }}>Extracted Resume Profile</h3>
          {activeProfile.summary ? <p className="muted" style={{ margin: 0 }}>{activeProfile.summary}</p> : null}
          <div>
            <div className="label">Normalized Skills ({activeProfile.skills.length})</div>
            <div className="pill-list">
              {activeProfile.skills.map((sk) => (
                <span key={sk.skill_id} className="badge badge-ok" title={sk.evidence ?? ""}>
                  {sk.skill_name} ({Math.round(sk.confidence_score * 100)}%)
                </span>
              ))}
            </div>
          </div>
          <div className="grid-3">
            <div><strong>Education entries:</strong> {activeProfile.education.length}</div>
            <div><strong>Experience entries:</strong> {activeProfile.experience.length}</div>
            <div><strong>Projects:</strong> {activeProfile.projects.length}</div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
