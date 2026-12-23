import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Bot, PlusCircle, Send, ShieldCheck } from "lucide-react";
import { ApiError, apiRequest } from "../../shared/api/client";
import type {
  ConversationMessageDTO,
  ConversationSessionDTO,
  ResumeDTO,
} from "../../shared/types/api";

const SAMPLE_PROMPTS = [
  "Analyze my latest resume.",
  "Which career should I choose?",
  "What skills am I missing for AI engineering?",
  "Compare AI Engineering and Data Science for me.",
  "Create a six-month learning roadmap.",
];

export function AssistantPage() {
  const [sessions, setSessions] = useState<ConversationSessionDTO[]>([]);
  const [resumes, setResumes] = useState<ResumeDTO[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>("");
  const [messages, setMessages] = useState<ConversationMessageDTO[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMessages = useCallback(async (sessionId: string) => {
    const data = await apiRequest<ConversationMessageDTO[]>(`/assistant/sessions/${sessionId}/messages`);
    setMessages(data);
  }, []);

  useEffect(() => {
    Promise.all([
      apiRequest<ConversationSessionDTO[]>("/assistant/sessions"),
      apiRequest<ResumeDTO[]>("/resumes"),
    ])
      .then(async ([sessList, resumeList]) => {
        setResumes(resumeList);
        if (sessList[0]) {
          setSessions(sessList);
          setActiveSessionId(sessList[0].id);
          await loadMessages(sessList[0].id);
        }
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load assistant sessions."));
  }, [loadMessages]);

  const handleNewSession = async () => {
    setError(null);
    try {
      const created = await apiRequest<ConversationSessionDTO>("/assistant/sessions", {
        method: "POST",
        body: JSON.stringify({
          title: `Career Session ${sessions.length + 1}`,
          resume_id: resumes[0]?.id ?? null,
        }),
      });
      setSessions((prev) => [created, ...prev]);
      setActiveSessionId(created.id);
      setMessages([]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to create session.");
    }
  };

  const dispatchMessage = async (text: string, userApproved = false) => {
    if (!text.trim()) return;
    setError(null);
    setSending(true);
    try {
      let targetSessionId = activeSessionId;
      if (!targetSessionId) {
        const created = await apiRequest<ConversationSessionDTO>("/assistant/sessions", {
          method: "POST",
          body: JSON.stringify({
            title: "Career Advisory Session",
            resume_id: resumes[0]?.id ?? null,
          }),
        });
        setSessions((prev) => [created, ...prev]);
        targetSessionId = created.id;
        setActiveSessionId(created.id);
      }

      await apiRequest<ConversationMessageDTO>(`/assistant/sessions/${targetSessionId}/messages`, {
        method: "POST",
        body: JSON.stringify({ content: text, user_approved: userApproved }),
      });
      setInput("");
      await loadMessages(targetSessionId);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Assistant request failed.");
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    await dispatchMessage(input, false);
  };

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>AI Career Assistant</h1>
          <p className="muted" style={{ marginTop: 6 }}>
            Central LangGraph Coordinator grounded in your actual resume, skills, and saved analyses.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          {sessions.length > 0 ? (
            <select
              className="input"
              style={{ width: 210 }}
              value={activeSessionId}
              onChange={(e) => {
                setActiveSessionId(e.target.value);
                void loadMessages(e.target.value);
              }}
            >
              {sessions.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select>
          ) : null}
          <button type="button" className="btn btn-secondary" onClick={() => void handleNewSession()}>
            <PlusCircle size={15} /> New Chat
          </button>
        </div>
      </div>

      {error ? <div className="error-banner">{error}</div> : null}

      <div className="pill-list">
        {SAMPLE_PROMPTS.map((q) => (
          <button key={q} type="button" className="btn btn-secondary" onClick={() => void dispatchMessage(q, false)}>
            {q}
          </button>
        ))}
      </div>

      <div className="card" style={{ minHeight: 360, maxHeight: 520, overflowY: "auto", display: "grid", gap: 12, alignContent: "start" }}>
        {messages.length === 0 ? (
          <div className="muted" style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Bot size={18} color="#818cf8" />
            <span>Ask any question about your resume, career matches, skill gaps, or learning roadmap.</span>
          </div>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              style={{
                padding: 12,
                borderRadius: 10,
                background: m.role === "user" ? "rgba(99, 102, 241, 0.16)" : "var(--bg)",
                border: "1px solid var(--border)",
                display: "grid",
                gap: 8,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem" }}>
                <strong>{m.role === "user" ? "You" : "Career Intelligence Coordinator"}</strong>
                {m.metadata_json.agents_invoked?.length ? (
                  <span className="badge">Agents: {m.metadata_json.agents_invoked.join(", ")}</span>
                ) : null}
              </div>
              <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.55 }}>{m.content}</div>
              {m.metadata_json.requires_approval ? (
                <div>
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={sending}
                    onClick={() => void dispatchMessage("Approve and proceed with generating my learning roadmap.", true)}
                  >
                    <ShieldCheck size={15} /> Approve Action ({m.metadata_json.pending_action})
                  </button>
                </div>
              ) : null}
            </div>
          ))
        )}
      </div>

      <form onSubmit={handleSubmit} style={{ display: "flex", gap: 10 }}>
        <input
          className="input"
          placeholder="Ask about your resume, career fit, skill gaps, or request a roadmap..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button className="btn btn-primary" type="submit" disabled={sending || !input.trim()}>
          <Send size={15} />
          <span>{sending ? "Thinking..." : "Send"}</span>
        </button>
      </form>
    </div>
  );
}
