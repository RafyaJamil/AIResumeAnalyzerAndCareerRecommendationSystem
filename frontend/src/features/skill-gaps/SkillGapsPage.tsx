import { Target } from "lucide-react";
import { EmptyState } from "../../shared/components/EmptyState";

export function SkillGapsPage() {
  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Skill Gap Analysis</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Deterministic weighted comparison across matched, weak, and missing skills.
        </p>
      </div>
      <EmptyState
        icon={<Target size={32} />}
        title="No skill gap reports generated yet"
        description="The deterministic SkillGapCalculator is implemented and unit-tested on the backend. Reports will appear once resume skills and career paths are populated."
      />
    </div>
  );
}
