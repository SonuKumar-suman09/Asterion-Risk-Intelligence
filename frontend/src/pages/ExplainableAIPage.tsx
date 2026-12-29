import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { formatINR } from "@/lib/utils";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { ChartTooltip } from "@/components/ui/ChartTooltip";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { explanationService } from "@/services/explanationService";
import { predictionService } from "@/services/predictionService";

export function ExplainableAIPage() {
  const [selectedPredictionId, setSelectedPredictionId] = useState<string>("");

  const predictionsQuery = useQuery({
    queryKey: ["predictions", "all"],
    queryFn: () => predictionService.list({ limit: 50 }),
  });

  const activePredictionId =
    selectedPredictionId || predictionsQuery.data?.[0]?.id || "";

  const globalQuery = useQuery({
    queryKey: ["shap-global"],
    queryFn: () => explanationService.getGlobalImportance(200),
  });

  const localQuery = useQuery({
    queryKey: ["shap-local", activePredictionId],
    queryFn: () => explanationService.getLocal(activePredictionId),
    enabled: Boolean(activePredictionId),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Explainable AI (SHAP)
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Inspect global feature attributions and local prediction waterfall explanations tied to the exact model artifact.
        </p>
      </div>

      {/* Global Feature Importance */}
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-asterion-text">
              Global Feature Importance (Mean |SHAP|)
            </h2>
            {globalQuery.data && (
              <p className="text-xs text-asterion-muted">
                Model: {globalQuery.data.model_name} ({globalQuery.data.model_version}) ·{" "}
                {globalQuery.data.sample_size} sampled records
              </p>
            )}
          </div>
          <Badge tone="teal">Active Model</Badge>
        </CardHeader>
        <CardContent>
          {globalQuery.isLoading ? (
            <LoadingState label="Computing global SHAP importance..." />
          ) : !globalQuery.data?.features.length ? (
            <EmptyState
              title="No global importance available"
              description="Train and activate a model to inspect global SHAP feature attributions."
            />
          ) : (
            <div className="space-y-3">
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={[...globalQuery.data.features].slice(0, 12).reverse()}
                    layout="vertical"
                    margin={{ top: 5, right: 24, left: 120, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      stroke="#94A3B8"
                      fontSize={11}
                      width={110}
                    />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="mean_abs_shap" fill="#14B8A6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="text-[11px] text-asterion-muted">
                {globalQuery.data.disclaimer}
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Local Prediction Explanation */}
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-asterion-text">
              Local Prediction Waterfall &amp; Feature Contributions
            </h2>
            <p className="text-xs text-asterion-muted">
              Select a scored application to inspect how individual features shifted the model output.
            </p>
          </div>
          {predictionsQuery.data && predictionsQuery.data.length > 0 && (
            <select
              value={activePredictionId}
              onChange={(e) => setSelectedPredictionId(e.target.value)}
              className="max-w-xs rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            >
              {predictionsQuery.data.map((p) => (
                <option key={p.id} value={p.id}>
                  {formatINR(p.input_features.loan_amnt)} · Grade{" "}
                  {p.input_features.loan_grade} ·{" "}
                  {(p.default_probability * 100).toFixed(1)}% (
                  {p.risk_category.toUpperCase()})
                </option>
              ))}
            </select>
          )}
        </CardHeader>
        <CardContent>
          {!activePredictionId ? (
            <EmptyState
              title="No predictions to explain yet"
              description="Score an application in Credit Assessment first to generate local SHAP waterfall explanations."
            />
          ) : localQuery.isLoading ? (
            <LoadingState label="Computing local SHAP attributions..." />
          ) : localQuery.data ? (
            <div className="space-y-6">
              <div className="flex flex-wrap items-center gap-4 text-xs">
                <span className="text-asterion-muted">
                  Predicted Default Probability:{" "}
                  <strong className="text-asterion-text">
                    {(localQuery.data.default_probability * 100).toFixed(2)}%
                  </strong>
                </span>
                <span className="text-asterion-muted">
                  SHAP Base Value (log-odds):{" "}
                  <strong className="font-mono text-asterion-text">
                    {localQuery.data.base_value.toFixed(4)}
                  </strong>
                </span>
                <span className="text-asterion-muted">
                  Model:{" "}
                  <strong className="font-mono text-asterion-text">
                    {localQuery.data.model_name} ({localQuery.data.model_version})
                  </strong>
                </span>
              </div>

              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={localQuery.data.contributions.slice(0, 12)}
                    layout="vertical"
                    margin={{ top: 5, right: 24, left: 120, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      stroke="#94A3B8"
                      fontSize={11}
                      width={110}
                    />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="shap_value" radius={[0, 4, 4, 0]}>
                      {localQuery.data.contributions.slice(0, 12).map((item) => (
                        <Cell
                          key={item.feature}
                          fill={item.shap_value >= 0 ? "#F43F5E" : "#10B981"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-rose-500/20 bg-rose-500/5 p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-rose-300">
                    Top Risk-Increasing Factors
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs">
                    {localQuery.data.top_risk_increasing.map((f) => (
                      <li
                        key={f.feature}
                        className="flex items-center justify-between"
                      >
                        <span className="font-mono text-asterion-text">
                          {f.feature}
                        </span>
                        <span className="font-mono text-rose-300">
                          +{f.shap_value.toFixed(4)}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                    Top Risk-Decreasing Factors
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs">
                    {localQuery.data.top_risk_decreasing.map((f) => (
                      <li
                        key={f.feature}
                        className="flex items-center justify-between"
                      >
                        <span className="font-mono text-asterion-text">
                          {f.feature}
                        </span>
                        <span className="font-mono text-emerald-300">
                          {f.shap_value.toFixed(4)}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <p className="rounded-lg border border-asterion-border bg-asterion-bg p-3 text-[11px] text-asterion-muted">
                {localQuery.data.disclaimer}
              </p>
            </div>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
