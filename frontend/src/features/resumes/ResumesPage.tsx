import { useCallback, useEffect, useState, type FormEvent } from "react";
import { FileText, Trash2, UploadCloud } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { EmptyState } from "../../shared/components/EmptyState";
import type { ResumeDTO } from "../../shared/types/api";

export function ResumesPage() {
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [title, setTitle] = useState("");
  const [roleHint, setRoleHint] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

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
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("title", title);
      if (roleHint.trim()) formData.append("target_role_hint", roleHint.trim());
      formData.append("file", file);
      await apiRequest("/resumes", { method: "POST", body: formData });
      setTitle("");
      setRoleHint("");
      setFile(null);
      await loadResumes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Resume upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiRequest<void>(`/resumes/${id}`, { method: "DELETE" });
      await loadResumes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to delete resume.");
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Resumes</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Upload PDF, DOCX, or TXT resumes to store versions and prepare AI parsing jobs.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <form className="card" onSubmit={handleUpload} style={{ display: "grid", gap: 14 }}>
        <div className="grid-2">
          <div>
            <label className="label" htmlFor="resume-title">Resume Title</label>
            <input
              id="resume-title"
              className="input"
              required
              placeholder="e.g. Backend Engineer 2026"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label className="label" htmlFor="role-hint">Target Role (Optional)</label>
            <input
              id="role-hint"
              className="input"
              placeholder="e.g. Senior ML Engineer"
              value={roleHint}
              onChange={(e) => setRoleHint(e.target.value)}
            />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="resume-file">File (PDF, DOCX, TXT)</label>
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
          description="Upload a resume above to persist it in PostgreSQL and your configured file storage backend."
        />
      ) : (
        <div style={{ display: "grid", gap: 12 }}>
          {resumes.map((resume) => (
            <div key={resume.id} className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
              <div>
                <strong>{resume.title}</strong>
                <div className="muted" style={{ fontSize: "0.86rem", marginTop: 4 }}>
                  {resume.target_role_hint ?? "No target role specified"} • v{resume.current_version_number}
                  {resume.versions[0] ? ` • ${resume.versions[0].status}` : ""}
                </div>
              </div>
              <button type="button" className="btn btn-secondary" onClick={() => void handleDelete(resume.id)}>
                <Trash2 size={15} />
                <span>Delete</span>
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
