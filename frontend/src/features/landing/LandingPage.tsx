import { ArrowRight, Bot, Briefcase, FileSearch, GraduationCap, ShieldCheck, Target } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../../features/auth/AuthContext";

const capabilities = [
  {
    icon: FileSearch,
    title: "13-Module Resume Audit",
    desc: "Grammar, formatting, section completeness, weak verbs, impact metrics, and HITL rewrite review.",
  },
  {
    icon: Briefcase,
    title: "Hybrid Career Discovery",
    desc: "TF-IDF, BGE/SBERT embeddings, cross-encoder reranking, and ESCO/O*NET skill matching.",
  },
  {
    icon: Target,
    title: "Evidence-Based Skill Gaps",
    desc: "Distinguishes strongly demonstrated vs. mentioned-only skills with prerequisite prioritization.",
  },
  {
    icon: GraduationCap,
    title: "Adaptive Learning Roadmaps",
    desc: "Weekly milestones paced to 5, 10, or 15+ hrs/week with curated, verified resources.",
  },
  {
    icon: Bot,
    title: "LangGraph AI Coordinator",
    desc: "Multi-agent conversational assistant grounded strictly in your stored resume and reports.",
  },
  {
    icon: ShieldCheck,
    title: "Privacy & Prompt-Injection Guard",
    desc: "Argon2id auth, user-isolated data, sanitized untrusted resume text, and approval gates.",
  },
];

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="hero-gradient" style={{ minHeight: "100vh", padding: "40px 24px" }}>
      <div style={{ maxWidth: 1120, margin: "0 auto", display: "grid", gap: 40 }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div className="brand" style={{ padding: 0 }}>
            <Bot size={26} className="brand-icon" />
            <span style={{ fontSize: "1.15rem" }}>CareerLens AI</span>
          </div>
          <div style={{ display: "flex", gap: 12 }}>
            {user ? (
              <Link className="btn btn-primary" to="/dashboard">
                Open Dashboard <ArrowRight size={16} />
              </Link>
            ) : (
              <>
                <Link className="btn btn-secondary" to="/login">Sign in</Link>
                <Link className="btn btn-primary" to="/register">Get Started</Link>
              </>
            )}
          </div>
        </header>

        <section className="card" style={{ padding: "44px 36px", display: "grid", gap: 18 }}>
          <span className="badge badge-ok" style={{ width: "fit-content" }}>
            Agentic AI • FastAPI • PostgreSQL + pgvector • LangGraph
          </span>
          <h1 style={{ margin: 0, fontSize: "clamp(2rem, 4vw, 3rem)", lineHeight: 1.15 }}>
            Intelligent Resume Analysis &amp; Evidence-Based Career Guidance
          </h1>
          <p className="muted" style={{ margin: 0, maxWidth: 720, fontSize: "1.05rem", lineHeight: 1.6 }}>
            Upload your PDF or DOCX resume to extract structured skills, run a multi-module audit
            with human-in-the-loop rewrite approvals, discover matching ESCO/O*NET career paths,
            close prioritized skill gaps, and chat with a LangGraph Career Coordinator.
          </p>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 8 }}>
            <Link className="btn btn-primary" to={user ? "/resumes" : "/register"}>
              {user ? "Upload a Resume" : "Create Free Account"} <ArrowRight size={16} />
            </Link>
            <Link className="btn btn-secondary" to={user ? "/dashboard" : "/login"}>
              {user ? "Go to Dashboard" : "Sign In"}
            </Link>
          </div>
        </section>

        <section className="grid-3">
          {capabilities.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card" style={{ display: "grid", gap: 10 }}>
              <Icon size={22} className="brand-icon" />
              <h3 style={{ margin: 0, fontSize: "1.05rem" }}>{title}</h3>
              <p className="muted" style={{ margin: 0, fontSize: "0.9rem", lineHeight: 1.5 }}>{desc}</p>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
