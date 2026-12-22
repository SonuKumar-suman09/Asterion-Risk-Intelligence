import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { monitoringService } from "@/services/monitoringService";
import { useAuth } from "@/context/AuthContext";

const DRIFT_TONE: Record<string, "low" | "medium" | "high"> = {
  stable: "low",
  moderate_shift: "medium",
  significant_drift: "high",
};

export function ModelMonitoringPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [costFpInr, setCostFpInr] = useState(5000);
  const [costFnInr, setCostFnInr] = useState(50000);

  const overviewQuery = useQuery({
    queryKey: ["monitoring-overview"],
    queryFn: () => monitoringService.getOverview(),
  });

  const driftQuery = useQuery({
    queryKey: ["monitoring-drift"],
    queryFn: () => monitoringService.getDrift(),
  });

  const costQuery = useQuery({
    queryKey: ["cost-optimization", costFpInr, costFnInr],
    queryFn: () =>
      monitoringService.optimizeCost({
        cost_fp_inr: costFpInr,
        cost_fn_inr: costFnInr,
      }),
  });

  const snapshotsQuery = useQuery({
    queryKey: ["monitoring-snapshots"],
    queryFn: () => monitoringService.listSnapshots(),
  });

  const captureSnapshotMutation = useMutation({
    mutationFn: () => monitoringService.captureSnapshot(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["monitoring-snapshots"] });
    },
  });

  const activateMutation = useMutation({
    mutationFn: (modelId: string) => monitoringService.activateModel(modelId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["monitoring-overview"] });
    },
  });

  const ov = overviewQuery.data;
  const drift = driftQuery.data;

  const activeModel =
    ov?.registered_models.find((m) => m.is_active) ?? ov?.registered_models[0];
  const calReport = activeModel?.calibration_report;
  const calMethods = calReport?.methods;
  const calibrationChartData =
    calMethods?.uncalibrated?.curve.map((pt, idx) => ({
      bin: pt.mean_predicted,
      perfect: pt.mean_predicted,
      uncalibrated: pt.fraction_positive,
      sigmoid: calMethods.sigmoid?.curve[idx]?.fraction_positive ?? null,
      isotonic: calMethods.isotonic?.curve[idx]?.fraction_positive ?? null,
    })) ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            Model Monitoring &amp; Governance
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Monitor registered model versions, PSI data drift, prediction score distributions, verified performance, and fairness.
          </p>
        </div>
        {ov && (
          <Badge tone="neutral">
            Ref Dataset: {ov.reference_row_count.toLocaleString()} rows
          </Badge>
        )}
      </div>

      {overviewQuery.isLoading ? (
        <LoadingState label="Loading model monitoring telemetry..." />
      ) : !ov ? (
        <EmptyState
          title="Monitoring telemetry unavailable"
          description="Train and register a model to begin monitoring."
        />
      ) : (
        <div className="space-y-6">
          {/* Model Registry Comparison */}
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-asterion-text">
                Model Registry &amp; Test Comparison
              </h2>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-asterion-border text-asterion-muted">
                    <th className="pb-2 font-medium">Model</th>
                    <th className="pb-2 font-medium">Version</th>
                    <th className="pb-2 font-medium">ROC-AUC</th>
                    <th className="pb-2 font-medium">PR-AUC</th>
                    <th className="pb-2 font-medium">F1</th>
                    <th className="pb-2 font-medium">Brier</th>
                    <th className="pb-2 font-medium">Status</th>
                    {user?.role === "admin" && (
                      <th className="pb-2 font-medium">Action</th>
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-asterion-border">
                  {ov.registered_models.map((m) => {
                    const tm = m.metrics[0];
                    return (
                      <tr key={m.id}>
                        <td className="py-2.5 font-mono text-asterion-text">
                          {m.model_name}
                        </td>
                        <td className="py-2.5 font-mono text-asterion-muted">
                          {m.version}
                        </td>
                        <td className="py-2.5 font-mono text-asterion-text">
                          {tm?.roc_auc ?? "—"}
                        </td>
                        <td className="py-2.5 font-mono text-asterion-text">
                          {tm?.pr_auc ?? "—"}
                        </td>
                        <td className="py-2.5 font-mono text-asterion-text">
                          {tm?.f1_score ?? "—"}
                        </td>
                        <td className="py-2.5 font-mono text-asterion-text">
                          {tm?.brier_score ?? "—"}
                        </td>
                        <td className="py-2.5">
                          <Badge tone={m.is_active ? "teal" : "neutral"}>
                            {m.is_active ? "ACTIVE" : "STANDBY"}
                          </Badge>
                        </td>
                        {user?.role === "admin" && (
                          <td className="py-2.5">
                            {!m.is_active && (
                              <Button
                                size="sm"
                                variant="secondary"
                                onClick={() => activateMutation.mutate(m.id)}
                              >
                                Activate
                              </Button>
                            )}
                          </td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </CardContent>
          </Card>

          {/* Prediction Distribution & Live Verified Performance */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Prediction Score Distribution ({ov.prediction_volume_total} scored)
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov.prediction_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="bin_label" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#111827",
                        borderColor: "#1E293B",
                        color: "#F8FAFC",
                      }}
                    />
                    <Bar dataKey="count" fill="#14B8A6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Live Verified Performance
                </h2>
              </CardHeader>
              <CardContent>
                {ov.live_performance ? (
                  <div className="grid grid-cols-2 gap-4 text-xs sm:grid-cols-3">
                    <div>
                      <span className="text-asterion-muted">Verified Labels</span>
                      <p className="mt-1 text-lg font-bold text-asterion-text">
                        {ov.live_performance.verified_count}
                      </p>
                    </div>
                    <div>
                      <span className="text-asterion-muted">ROC-AUC</span>
                      <p className="mt-1 text-lg font-bold text-asterion-accent">
                        {ov.live_performance.roc_auc ?? "N/A"}
                      </p>
                    </div>
                    <div>
                      <span className="text-asterion-muted">PR-AUC</span>
                      <p className="mt-1 text-lg font-bold text-asterion-text">
                        {ov.live_performance.pr_auc ?? "N/A"}
                      </p>
                    </div>
                    <div>
                      <span className="text-asterion-muted">F1 Score</span>
                      <p className="mt-1 text-lg font-bold text-asterion-text">
                        {ov.live_performance.f1_score}
                      </p>
                    </div>
                    <div>
                      <span className="text-asterion-muted">Precision</span>
                      <p className="mt-1 text-lg font-bold text-asterion-text">
                        {ov.live_performance.precision_score}
                      </p>
                    </div>
                    <div>
                      <span className="text-asterion-muted">Brier Score</span>
                      <p className="mt-1 text-lg font-bold text-asterion-text">
                        {ov.live_performance.brier_score}
                      </p>
                    </div>
                  </div>
                ) : (
                  <div className="rounded-lg border border-asterion-border bg-asterion-bg p-4 text-xs text-asterion-muted">
                    {ov.live_performance_status} Live accuracy and AUC are never estimated without verified ground-truth outcomes.
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Probability Calibration & Reliability Curve */}
          {calMethods && (
            <Card>
              <CardHeader className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-asterion-text">
                    Probability Calibration &amp; Reliability Curve
                  </h2>
                  <p className="text-xs text-asterion-muted">
                    Model: {activeModel?.model_name} ({activeModel?.version}) ·
                    Selected calibrator:{" "}
                    <span className="font-mono text-asterion-accent">
                      {calReport?.selected_method ?? "sigmoid"}
                    </span>
                  </p>
                </div>
                <Badge tone="teal">Validation-Selected</Badge>
              </CardHeader>
              <CardContent className="grid gap-6 lg:grid-cols-2">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-asterion-border text-asterion-muted">
                        <th className="pb-2 font-medium">Method</th>
                        <th className="pb-2 font-medium">Brier Score</th>
                        <th className="pb-2 font-medium">ECE</th>
                        <th className="pb-2 font-medium">Log Loss</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-asterion-border">
                      {(["uncalibrated", "sigmoid", "isotonic"] as const).map(
                        (method) => {
                          const stats = calMethods[method];
                          if (!stats) return null;
                          return (
                            <tr key={method}>
                              <td className="py-2.5 font-mono text-asterion-text">
                                {method}
                                {calReport?.selected_method === method && (
                                  <Badge tone="teal" className="ml-2">
                                    ACTIVE
                                  </Badge>
                                )}
                              </td>
                              <td className="py-2.5 font-mono text-asterion-text">
                                {stats.brier_score.toFixed(4)}
                              </td>
                              <td className="py-2.5 font-mono text-asterion-text">
                                {stats.ece !== undefined ? stats.ece.toFixed(4) : "—"}
                              </td>
                              <td className="py-2.5 font-mono text-asterion-muted">
                                {stats.log_loss.toFixed(4)}
                              </td>
                            </tr>
                          );
                        }
                      )}
                    </tbody>
                  </table>
                </div>

                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={calibrationChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                      <XAxis
                        dataKey="bin"
                        type="number"
                        domain={[0, 1]}
                        stroke="#94A3B8"
                        fontSize={11}
                      />
                      <YAxis domain={[0, 1]} stroke="#94A3B8" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#111827",
                          borderColor: "#1E293B",
                          color: "#F8FAFC",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "11px" }} />
                      <Line
                        type="monotone"
                        dataKey="perfect"
                        stroke="#64748B"
                        strokeDasharray="4 4"
                        dot={false}
                        name="Perfect (y=x)"
                      />
                      <Line
                        type="monotone"
                        dataKey="uncalibrated"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        name="Uncalibrated"
                      />
                      <Line
                        type="monotone"
                        dataKey="sigmoid"
                        stroke="#14B8A6"
                        strokeWidth={2}
                        name="Platt (Sigmoid)"
                      />
                      <Line
                        type="monotone"
                        dataKey="isotonic"
                        stroke="#38BDF8"
                        strokeWidth={2}
                        name="Isotonic"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Business Cost Optimization & Precision-Recall Trade-off */}
          <Card>
            <CardHeader className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-asterion-text">
                  Business Cost Optimization &amp; Threshold Analysis
                </h2>
                <p className="text-xs text-asterion-muted">
                  Optimize decision threshold using hypothetical False-Positive and False-Negative cost assumptions (₹).
                </p>
              </div>
              {costQuery.data?.available && costQuery.data.optimal_threshold !== null && (
                <Badge tone="teal">
                  Optimal Threshold: {costQuery.data.optimal_threshold} (₹
                  {costQuery.data.min_expected_total_cost_inr?.toLocaleString("en-IN")})
                </Badge>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-end gap-4">
                <div>
                  <label className="block text-xs text-asterion-muted">
                    False Positive Cost (₹) — Rejected Good Loan
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={costFpInr}
                    onChange={(e) => setCostFpInr(Math.max(1, Number(e.target.value)))}
                    className="mt-1 w-48 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                  />
                </div>
                <div>
                  <label className="block text-xs text-asterion-muted">
                    False Negative Cost (₹) — Missed Default
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={costFnInr}
                    onChange={(e) => setCostFnInr(Math.max(1, Number(e.target.value)))}
                    className="mt-1 w-48 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                  />
                </div>
              </div>

              {!costQuery.data?.available ? (
                <div className="rounded-lg border border-asterion-border bg-asterion-bg p-4 text-xs text-asterion-muted">
                  {costQuery.data?.message ?? "Loading threshold cost analysis..."}
                </div>
              ) : (
                <>
                  <div className="grid gap-6 lg:grid-cols-2">
                    <div className="h-64">
                      <p className="mb-2 text-xs font-medium text-asterion-muted">
                        Expected Classification Cost (₹) by Threshold
                      </p>
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={costQuery.data.thresholds}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                          <XAxis dataKey="threshold" stroke="#94A3B8" fontSize={11} />
                          <YAxis stroke="#94A3B8" fontSize={11} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#111827",
                              borderColor: "#1E293B",
                              color: "#F8FAFC",
                            }}
                          />
                          <Line
                            type="monotone"
                            dataKey="expected_total_cost_inr"
                            stroke="#F43F5E"
                            strokeWidth={2}
                            name="Expected Cost (₹)"
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>

                    <div className="h-64">
                      <p className="mb-2 text-xs font-medium text-asterion-muted">
                        Precision–Recall Trade-off by Threshold
                      </p>
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={costQuery.data.thresholds}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                          <XAxis dataKey="threshold" stroke="#94A3B8" fontSize={11} />
                          <YAxis domain={[0, 1]} stroke="#94A3B8" fontSize={11} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#111827",
                              borderColor: "#1E293B",
                              color: "#F8FAFC",
                            }}
                          />
                          <Legend wrapperStyle={{ fontSize: "11px" }} />
                          <Line
                            type="monotone"
                            dataKey="precision"
                            stroke="#14B8A6"
                            strokeWidth={2}
                            name="Precision"
                          />
                          <Line
                            type="monotone"
                            dataKey="recall"
                            stroke="#38BDF8"
                            strokeWidth={2}
                            name="Recall"
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <p className="rounded-lg border border-asterion-border bg-asterion-bg p-3 text-[11px] text-asterion-muted">
                    {costQuery.data.disclaimer}
                  </p>
                </>
              )}
            </CardContent>
          </Card>

          {/* PSI Feature Drift */}
          <Card>
            <CardHeader className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-asterion-text">
                  Data Drift &amp; Population Stability Index (PSI)
                </h2>
                {drift && (
                  <p className="text-xs text-asterion-muted">
                    Inference sample: {drift.current_sample_count} records ·
                    Reference: {drift.reference_row_count.toLocaleString()} training rows
                  </p>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                {drift?.overall_psi !== null && drift?.overall_psi !== undefined && (
                  <Badge tone={DRIFT_TONE[drift.overall_status] ?? "neutral"}>
                    Feature PSI: {drift.overall_psi} ({drift.overall_status})
                  </Badge>
                )}
                {drift?.prediction_drift_psi !== null &&
                  drift?.prediction_drift_psi !== undefined && (
                    <Badge
                      tone={
                        DRIFT_TONE[drift.prediction_drift_status ?? ""] ?? "neutral"
                      }
                    >
                      Prediction Drift PSI: {drift.prediction_drift_psi}
                    </Badge>
                  )}
              </div>
            </CardHeader>
            <CardContent>
              {drift?.sample_size_warning && (
                <div className="mb-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                  {drift.sample_size_warning}
                </div>
              )}
              {!drift?.features.length ? (
                <p className="text-xs text-asterion-muted">
                  Score applications in Credit Assessment to measure feature distribution drift against the training reference.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-asterion-border text-asterion-muted">
                        <th className="pb-2 font-medium">Feature</th>
                        <th className="pb-2 font-medium">Type</th>
                        <th className="pb-2 font-medium">PSI</th>
                        <th className="pb-2 font-medium">Reference</th>
                        <th className="pb-2 font-medium">Current</th>
                        <th className="pb-2 font-medium">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-asterion-border">
                      {drift.features.map((f) => (
                        <tr key={f.feature}>
                          <td className="py-2 font-mono text-asterion-text">
                            {f.feature}
                          </td>
                          <td className="py-2 text-asterion-muted">
                            {f.feature_type}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {f.psi.toFixed(4)}
                          </td>
                          <td className="py-2 font-mono text-asterion-muted">
                            {f.reference_summary}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {f.current_summary}
                          </td>
                          <td className="py-2">
                            <Badge tone={DRIFT_TONE[f.status] ?? "neutral"}>
                              {f.status.replace("_", " ").toUpperCase()}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Historical Drift Snapshots */}
          <Card>
            <CardHeader className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-asterion-text">
                  Historical Drift Snapshots
                </h2>
                <p className="text-xs text-asterion-muted">
                  Track feature drift (PSI) separately from verified-outcome performance over time.
                </p>
              </div>
              <Button
                size="sm"
                variant="secondary"
                disabled={captureSnapshotMutation.isPending}
                onClick={() => captureSnapshotMutation.mutate()}
              >
                {captureSnapshotMutation.isPending
                  ? "Capturing..."
                  : "Capture Snapshot"}
              </Button>
            </CardHeader>
            <CardContent>
              {!snapshotsQuery.data?.length ? (
                <p className="text-xs text-asterion-muted">
                  No historical snapshots recorded yet. Click Capture Snapshot to log current drift and verified performance.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-asterion-border text-asterion-muted">
                        <th className="pb-2 font-medium">Recorded At</th>
                        <th className="pb-2 font-medium">Ref Version</th>
                        <th className="pb-2 font-medium">Sample Size</th>
                        <th className="pb-2 font-medium">Overall PSI</th>
                        <th className="pb-2 font-medium">Drift Status</th>
                        <th className="pb-2 font-medium">Verified ROC-AUC</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-asterion-border">
                      {snapshotsQuery.data.map((s) => (
                        <tr key={s.id}>
                          <td className="py-2 text-asterion-muted">
                            {new Date(s.recorded_at).toLocaleString()}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {s.reference_dataset_version}
                          </td>
                          <td className="py-2 text-asterion-text">
                            {s.current_sample_count}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {s.overall_psi !== null ? s.overall_psi.toFixed(4) : "—"}
                          </td>
                          <td className="py-2">
                            <Badge tone={DRIFT_TONE[s.overall_status] ?? "neutral"}>
                              {s.overall_status}
                            </Badge>
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {s.verified_roc_auc !== null
                              ? `${s.verified_roc_auc} (${s.verified_outcome_count} labels)`
                              : "Awaiting labels"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Fairness Evaluation */}
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-asterion-text">
                Responsible Fairness Evaluation
              </h2>
              <p className="text-xs text-asterion-muted">{ov.fairness_note}</p>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              {!ov.fairness_evaluation.length ? (
                <p className="text-xs text-asterion-muted">
                  No scored records available for group-level fairness evaluation yet.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Attribute</th>
                      <th className="pb-2 font-medium">Group</th>
                      <th className="pb-2 font-medium">Count</th>
                      <th className="pb-2 font-medium">Avg Pred Prob</th>
                      <th className="pb-2 font-medium">High-Risk Rate</th>
                      <th className="pb-2 font-medium">Verified Default</th>
                      <th className="pb-2 font-medium">TPR (Equal Opp.)</th>
                      <th className="pb-2 font-medium">FPR / FNR</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {ov.fairness_evaluation.map((row) => (
                      <tr key={`${row.attribute}-${row.group}`}>
                        <td className="py-2 font-mono text-asterion-muted">
                          {row.attribute}
                        </td>
                        <td className="py-2 font-medium text-asterion-text">
                          {row.group}
                          {row.low_sample_warning && (
                            <span className="ml-1.5 text-[10px] text-amber-400">
                              (n&lt;10)
                            </span>
                          )}
                        </td>
                        <td className="py-2 text-asterion-text">{row.count}</td>
                        <td className="py-2 font-mono text-asterion-text">
                          {(row.avg_predicted_probability * 100).toFixed(2)}%
                        </td>
                        <td className="py-2 font-mono text-asterion-text">
                          {(row.high_risk_rate * 100).toFixed(2)}%
                        </td>
                        <td className="py-2 font-mono text-asterion-muted">
                          {row.verified_default_rate !== null
                            ? `${(row.verified_default_rate * 100).toFixed(2)}%`
                            : "N/A"}
                        </td>
                        <td className="py-2 font-mono text-asterion-text">
                          {row.tpr !== null && row.tpr !== undefined
                            ? `${(row.tpr * 100).toFixed(1)}%`
                            : "N/A"}
                        </td>
                        <td className="py-2 font-mono text-asterion-muted">
                          {row.fpr !== null && row.fpr !== undefined
                            ? `${(row.fpr * 100).toFixed(1)}%`
                            : "N/A"}{" "}
                          /{" "}
                          {row.fnr !== null && row.fnr !== undefined
                            ? `${(row.fnr * 100).toFixed(1)}%`
                            : "N/A"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
