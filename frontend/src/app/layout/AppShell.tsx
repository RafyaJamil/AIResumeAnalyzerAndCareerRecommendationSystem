import {
  Bot,
  Briefcase,
  FileSearch,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Target,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../../features/auth/AuthContext";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/resumes", label: "Resumes", icon: FileText },
  { to: "/analysis", label: "Analysis & Errors", icon: FileSearch },
  { to: "/careers", label: "Career Paths", icon: Briefcase },
  { to: "/skill-gaps", label: "Skill Gaps", icon: Target },
  { to: "/learning-plans", label: "Learning Roadmap", icon: GraduationCap },
  { to: "/assistant", label: "AI Assistant", icon: Bot },
];

export function AppShell() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Bot size={22} color="#818cf8" />
          <span>CareerLens AI</span>
        </div>

        <nav className="nav-list" aria-label="Primary navigation">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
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
          <span className="badge">{user?.full_name ?? "Guest"}</span>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
