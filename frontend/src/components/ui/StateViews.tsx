import type { ReactNode } from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";
import { Card, CardContent } from "./Card";
import { Button } from "./Button";

export function LoadingState({ label = "Loading data..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-asterion-muted">
      <Loader2 className="mb-3 h-7 w-7 animate-spin text-asterion-accent" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <Card>
      <CardContent className="flex flex-col items-center justify-center py-14 text-center">
        <div className="mb-4 rounded-full border border-asterion-border bg-asterion-surface p-3 text-asterion-accent">
          <Inbox className="h-6 w-6" />
        </div>
        <h3 className="text-base font-semibold text-asterion-text">{title}</h3>
        <p className="mt-1.5 max-w-md text-sm text-asterion-muted">
          {description}
        </p>
        {action && <div className="mt-5">{action}</div>}
      </CardContent>
    </Card>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="border-rose-500/30">
      <CardContent className="flex flex-col items-center justify-center py-12 text-center">
        <AlertTriangle className="mb-3 h-7 w-7 text-rose-400" />
        <h3 className="text-base font-semibold text-asterion-text">{title}</h3>
        <p className="mt-1 max-w-md text-sm text-asterion-muted">{message}</p>
        {onRetry && (
          <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
            Retry
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
