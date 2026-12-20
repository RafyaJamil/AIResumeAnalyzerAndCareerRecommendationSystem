import { Briefcase } from "lucide-react";
import { EmptyState } from "../../shared/components/EmptyState";

export function CareersPage() {
  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1 style={{ margin: 0 }}>Career Path Recommendations</h1>
        <p className="muted" style={{ marginTop: 6 }}>
          Hybrid pgvector semantic similarity and weighted skill-overlap rankings.
        </p>
      </div>
      <EmptyState
        icon={<Briefcase size={32} />}
        title="Career matching pending taxonomy seeding &amp; embeddings"
        description="Seed canonical career paths and run the Sentence Transformers embedding indexer in Phase 3 to generate live recommendations."
      />
    </div>
  );
}
