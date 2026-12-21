import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { alertService } from "@/services/alertService";
import { datasetService } from "@/services/datasetService";
import { ApiError } from "@/services/apiClient";
import type { AlertSeverity, AlertStatus } from "@/types/alert";

const SEVERITY_TONE: Record<AlertSeverity, "low" | "medium" | "high"> = {
  low: "low",
  medium: "medium",
  high: "high",
  critical: "high",
};

export function EarlyWarningPage() {
  const queryClient = useQueryClient();
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [severityFilter, setSeverityFilter] = useState<AlertSeverity | "">("");
  const [statusFilter, setStatusFilter] = useState<AlertStatus | "">("");
  const [scanMessage, setScanMessage] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetService.list(),
  });

  const alertsQuery = useQuery({
    queryKey: ["alerts", severityFilter, statusFilter],
    queryFn: () =>
      alertService.list({ severity: severityFilter, status: statusFilter }),
  });

  const scanMutation = useMutation({
    mutationFn: () =>
      alertService.scan({
        dataset_id: selectedDatasetId || null,
        contamination: 0.05,
      }),
    onSuccess: (res) => {
      setScanError(null);
      setScanMessage(
        `Scanned ${res.scanned_count} records and flagged ${res.anomalies_detected} statistical anomalies.`
      );
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
    onError: (err) => {
      setScanMessage(null);
      setScanError(
        err instanceof ApiError ? err.message : "Anomaly scan failed."
      );
    },
  });

  const reviewMutation = useMutation({
    mutationFn: ({
      id,
      status,
    }: {
      id: string;
      status: "reviewed" | "dismissed";
    }) =>
      alertService.review(id, {
        status,
        review_notes:
          status === "reviewed"
            ? "Reviewed by analyst."
            : "Dismissed after inspection.",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Early Warning System
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Isolation Forest multivariate anomaly detection. Flags unusual patterns for review without classifying fraud or default.
        </p>
      </div>

      {/* Scan Controls */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-asterion-text">
            Run Isolation Forest Anomaly Scan
          </h2>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="min-w-[240px] rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text"
            >
              <option value="">Recent Predictions</option>
              {datasetsQuery.data?.map((ds) => (
                <option key={ds.id} value={ds.id}>
                  Dataset: {ds.name} ({ds.row_count} rows)
                </option>
              ))}
            </select>

            <Button
              onClick={() => scanMutation.mutate()}
              disabled={scanMutation.isPending}
            >
              <AlertTriangle className="h-4 w-4" />
              {scanMutation.isPending ? "Scanning..." : "Run Anomaly Scan"}
            </Button>
          </div>

          {scanMessage && (
            <p className="mt-3 text-xs text-teal-300">{scanMessage}</p>
          )}
          {scanError && (
            <p className="mt-3 text-xs text-rose-300">{scanError}</p>
          )}
        </CardContent>
      </Card>

      {/* Alert Queue */}
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-asterion-text">
            Alert History
          </h2>
          <div className="flex flex-wrap gap-2">
            <select
              value={severityFilter}
              onChange={(e) =>
                setSeverityFilter(e.target.value as AlertSeverity | "")
              }
              className="rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            >
              <option value="">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) =>
                setStatusFilter(e.target.value as AlertStatus | "")
              }
              className="rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            >
              <option value="">All Statuses</option>
              <option value="open">Open</option>
              <option value="reviewed">Reviewed</option>
              <option value="dismissed">Dismissed</option>
            </select>
          </div>
        </CardHeader>
        <CardContent>
          {alertsQuery.isLoading ? (
            <LoadingState label="Loading anomaly alerts..." />
          ) : !alertsQuery.data?.length ? (
            <EmptyState
              title="No anomaly alerts recorded"
              description="Run an Isolation Forest scan on a dataset or scored predictions to surface unusual financial patterns."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-asterion-border text-asterion-muted">
                    <th className="pb-2 font-medium">Severity</th>
                    <th className="pb-2 font-medium">Score</th>
                    <th className="pb-2 font-medium">Rule</th>
                    <th className="pb-2 font-medium">Snapshot (Income / Loan / Rate)</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 font-medium">Review</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-asterion-border">
                  {alertsQuery.data.map((a) => (
                    <tr key={a.id}>
                      <td className="py-3">
                        <Badge tone={SEVERITY_TONE[a.severity]}>
                          {a.severity.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-3 font-mono text-asterion-text">
                        {a.anomaly_score.toFixed(4)}
                      </td>
                      <td className="py-3 text-asterion-muted">
                        {a.rule_triggered}
                      </td>
                      <td className="py-3 font-mono text-asterion-text">
                        ₹{a.feature_snapshot.person_income ?? "—"} / ₹
                        {a.feature_snapshot.loan_amnt ?? "—"} /{" "}
                        {a.feature_snapshot.loan_int_rate ?? "—"}%
                      </td>
                      <td className="py-3">
                        <Badge
                          tone={
                            a.status === "reviewed"
                              ? "teal"
                              : a.status === "dismissed"
                              ? "neutral"
                              : "medium"
                          }
                        >
                          {a.status.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-3">
                        {a.status === "open" ? (
                          <div className="flex gap-1.5">
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() =>
                                reviewMutation.mutate({
                                  id: a.id,
                                  status: "reviewed",
                                })
                              }
                            >
                              <CheckCircle2 className="h-3.5 w-3.5 text-teal-400" />
                              Review
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() =>
                                reviewMutation.mutate({
                                  id: a.id,
                                  status: "dismissed",
                                })
                              }
                            >
                              <XCircle className="h-3.5 w-3.5 text-slate-400" />
                              Dismiss
                            </Button>
                          </div>
                        ) : (
                          <span className="text-asterion-muted">
                            {a.review_notes ?? "Completed"}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
