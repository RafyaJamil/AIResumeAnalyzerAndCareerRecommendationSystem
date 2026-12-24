import { useState, type FormEvent } from "react";
import { KeyRound, User } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import { useAuth } from "../auth/AuthContext";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleProfileSave = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setStatusMsg(null);
    setSaving(true);
    try {
      await apiRequest("/auth/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName }),
      });
      await refreshUser();
      setStatusMsg("Profile updated successfully.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setStatusMsg(null);
    setSaving(true);
    try {
      await apiRequest("/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setStatusMsg("Password changed successfully.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to change password.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20, maxWidth: 680 }}>
      <div>
        <h1 style={{ margin: 0 }}>Profile &amp; Security Settings</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Manage your account profile and Argon2id-protected password.
        </p>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}
      {statusMsg ? <div className="badge badge-ok" style={{ padding: "10px 14px", borderRadius: 8 }}>{statusMsg}</div> : null}

      <form className="card" onSubmit={handleProfileSave} style={{ display: "grid", gap: 14 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <User size={18} className="brand-icon" />
          <strong>Account Details</strong>
        </div>
        <div>
          <label className="label" htmlFor="prof-email">Email</label>
          <input id="prof-email" className="input" disabled value={user?.email ?? ""} />
        </div>
        <div>
          <label className="label" htmlFor="prof-name">Full Name</label>
          <input
            id="prof-name"
            className="input"
            required
            minLength={2}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
        </div>
        <div>
          <button className="btn btn-primary" type="submit" disabled={saving}>
            Save Profile
          </button>
        </div>
      </form>

      <form className="card" onSubmit={handlePasswordChange} style={{ display: "grid", gap: 14 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <KeyRound size={18} className="brand-icon" />
          <strong>Change Password</strong>
        </div>
        <div>
          <label className="label" htmlFor="curr-pw">Current Password</label>
          <input
            id="curr-pw"
            className="input"
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
        </div>
        <div>
          <label className="label" htmlFor="new-pw">New Password (min 8 characters)</label>
          <input
            id="new-pw"
            className="input"
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
        </div>
        <div>
          <button className="btn btn-secondary" type="submit" disabled={saving}>
            Update Password
          </button>
        </div>
      </form>
    </div>
  );
}
