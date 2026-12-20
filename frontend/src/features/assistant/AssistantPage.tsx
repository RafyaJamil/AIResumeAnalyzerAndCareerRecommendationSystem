import { Bot } from "lucide-react";
import { EmptyState } from "../../shared/components/EmptyState";

export function AssistantPage() {
  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Conversational AI Career Assistant</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Grounded multi-turn coaching orchestrated by LangGraph.
        </p>
      </div>
      <EmptyState
        icon={<Bot size={32} />}
        title="LangGraph assistant orchestration ready for Phase 4"
        description="The StateGraph topology, routing policies, and conversation persistence tables are ready. Wire LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL_NAME to activate chat execution."
      />
    </div>
  );
}
