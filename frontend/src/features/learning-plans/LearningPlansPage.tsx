import { GraduationCap } from "lucide-react";
import { EmptyState } from "../../shared/components/EmptyState";

export function LearningPlansPage() {
  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Personalized Learning Roadmap</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Phased study plans and milestone progress linked to your skill gaps.
        </p>
      </div>
      <EmptyState
        icon={<GraduationCap size={32} />}
        title="No learning plans created yet"
        description="Configure an LLM provider and generate a skill gap report in Phase 4 to produce tailored milestones."
      />
    </div>
  );
}
