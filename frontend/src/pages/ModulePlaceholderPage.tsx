import { EmptyState } from "@/components/ui/StateViews";
import { Badge } from "@/components/ui/Badge";

interface ModulePlaceholderPageProps {
  title: string;
  description: string;
  phase: string;
}

export function ModulePlaceholderPage({
  title,
  description,
  phase,
}: ModulePlaceholderPageProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            {title}
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">{description}</p>
        </div>
        <Badge tone="neutral">Scheduled: {phase}</Badge>
      </div>

      <EmptyState
        title={`No ${title.toLowerCase()} records available yet`}
        description="ASTERION displays only verified backend and ML pipeline records. This module will be connected to live PostgreSQL data and trained model artifacts in its scheduled implementation phase."
      />
    </div>
  );
}
