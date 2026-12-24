import {
  Bot,
  Briefcase,
  FileSearch,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Settings,
  Sparkles,
  Target,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../../features/auth/AuthContext";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/resumes", label: "Upload Resume", icon: FileText },
  { to: "/analysis", label: "Analysis Report", icon: FileSearch },
  { to: "/suggestions", label: "Suggestions (HITL)", icon: Sparkles },
  { to: "/careers", label: "Career Matches", icon: Briefcase },
  { to: "/skill-gaps", label: "Skill Gaps", icon: Target },
  { to: "/learning-plans", label: "Learning Roadmap", icon: GraduationCap },
  { to: "/assistant", label: "AI Career Chat", icon: Bot },
  { to: "/profile", label: "Profile & Settings", icon: Settings },
];

export function AppShell() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Bot size={22} className="brand-icon" />
          <span>CareerLens AI</span>
        </div>

        <nav className="nav-list" aria-label="Primary navigation">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <button type="button" className="btn btn-secondary" onClick={() => void logout()}>
          <LogOut size={16} />
          <span>Sign out</span>
        </button>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <span className="muted" style={{ fontSize: "0.9rem" }}>
            AI Resume Analyzer &amp; Intelligent Career Recommendation System
          </span>
          <NavLink to="/profile" className="badge">
            {user?.full_name ?? "Guest"}
          </NavLink>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
