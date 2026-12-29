import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  Database,
  Download,
  FilterX,
  RefreshCw,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { ChartTooltip, RiskDonutTooltip } from "@/components/ui/ChartTooltip";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { analyticsService } from "@/services/analyticsService";
import { datasetService } from "@/services/datasetService";

const RISK_COLORS: Record<string, string> = {
  low: "#10B981",
  medium: "#F59E0B",
  high: "#F43F5E",
};

export function OverviewPage() {
  const queryClient = useQueryClient();
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [loanIntent, setLoanIntent] = useState("");
  const [homeOwnership, setHomeOwnership] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [exportError, setExportError] = useState<string | null>(null);

  const invalidDateRange = Boolean(dateFrom && dateTo && dateFrom > dateTo);
  const hasActiveFilters = Boolean(
    dateFrom || dateTo || riskCategory || loanIntent || homeOwnership
  );

  const filters = {
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
    risk_category: riskCategory || undefined,
    loan_intent: loanIntent || undefined,
    home_ownership: homeOwnership || undefined,
    page,
    page_size: pageSize,
  };

  const overviewQuery = useQuery({
    queryKey: ["analytics-overview", filters],
    queryFn: () => analyticsService.getOverview(filters),
    enabled: !invalidDateRange,
  });

  const sampleMutation = useMutation({
    mutationFn: () => datasetService.loadSample(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["analytics-overview"] });
      void queryClient.invalidateQueries({ queryKey: ["datasets"] });
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const data = overviewQuery.data;

  const clearAllFilters = () => {
    setDateFrom("");
    setDateTo("");
    setRiskCategory("");
    setLoanIntent("");
    setHomeOwnership("");
    setPage(1);
  };

  const handleExportCsv = async () => {
    setExportError(null);
    try {
      await analyticsService.downloadCsv({
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        risk_category: riskCategory || undefined,
        loan_intent: loanIntent || undefined,
        home_ownership: homeOwnership || undefined,
      });
    } catch (err) {
      setExportError(
        err instanceof Error ? err.message : "Failed to export predictions CSV."
      );
    }
  };

  const totalPages = data
    ? Math.max(1, Math.ceil(data.recent_total / data.recent_page_size))
    : 1;

  const pct = (part: number, total: number) =>
    total > 0 ? `${((part / total) * 100).toFixed(1)}%` : "0.0%";

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            Executive Overview
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Interactive credit risk intelligence, cross-filtered portfolio KPIs, and verified model evaluation.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => void overviewQuery.refetch()}
            disabled={overviewQuery.isFetching}
          >
            <RefreshCw
              className={`h-4 w-4 ${overviewQuery.isFetching ? "animate-spin" : ""}`}
            />
            Refresh
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void handleExportCsv()}
            disabled={!data?.total_applications || invalidDateRange}
          >
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>
      </div>

      {/* Global Filter Toolbar */}
      <Card>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <label className="block text-xs text-asterion-muted">From Date</label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setDateFrom(e.target.value);
                  setPage(1);
                }}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              />
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">To Date</label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setDateTo(e.target.value);
                  setPage(1);
                }}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              />
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">Risk Tier</label>
              <select
                value={riskCategory}
                onChange={(e) => {
                  setRiskCategory(e.target.value);
                  setPage(1);
                }}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              >
                <option value="">All Tiers</option>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">Loan Purpose</label>
              <select
                value={loanIntent}
                onChange={(e) => {
                  setLoanIntent(e.target.value);
                  setPage(1);
                }}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              >
                <option value="">All Purposes</option>
                {data?.available_loan_intents.map((intent) => (
                  <option key={intent} value={intent}>
                    {intent}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">
                Home Ownership
              </label>
              <select
                value={homeOwnership}
                onChange={(e) => {
                  setHomeOwnership(e.target.value);
                  setPage(1);
                }}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              >
                <option value="">All Ownerships</option>
                {data?.available_home_ownerships.map((own) => (
                  <option key={own} value={own}>
                    {own}
                  </option>
                ))}
              </select>
            </div>
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={clearAllFilters}>
                <FilterX className="h-4 w-4" />
                Clear Filters
              </Button>
            )}
          </div>

          {invalidDateRange && (
            <p className="text-xs text-rose-400">
              Invalid date range: &ldquo;From Date&rdquo; cannot be later than &ldquo;To Date&rdquo;.
            </p>
          )}
          {exportError && <p className="text-xs text-rose-400">{exportError}</p>}

          {hasActiveFilters && !invalidDateRange && (
            <div className="flex flex-wrap items-center gap-2 text-[11px] text-asterion-muted">
              <span>Active cross-filters:</span>
              {riskCategory && (
                <Badge tone={riskCategory as "low" | "medium" | "high"}>
                  Tier: {riskCategory.toUpperCase()}
                </Badge>
              )}
              {loanIntent && <Badge tone="teal">Purpose: {loanIntent}</Badge>}
              {homeOwnership && (
                <Badge tone="teal">Ownership: {homeOwnership}</Badge>
              )}
              {(dateFrom || dateTo) && (
                <Badge tone="neutral">
                  {dateFrom || "Start"} → {dateTo || "Now"}
                </Badge>
              )}
              <span className="italic">
                (Click chart slices or bars to toggle cross-filters)
              </span>
            </div>
          )}
        </CardContent>
      </Card>

      {invalidDateRange ? null : overviewQuery.isLoading ? (
        <LoadingState label="Computing executive analytics..." />
      ) : overviewQuery.isError ? (
        <ErrorState
          message="Could not load executive overview analytics."
          onRetry={() => void overviewQuery.refetch()}
        />
      ) : !data || data.total_applications === 0 ? (
        <EmptyState
          title="No scored predictions match these filters"
          description="Load the bundled 120-row credit-risk portfolio or upload your own CSV in Data Management to populate live Executive Overview metrics."
          action={
            hasActiveFilters ? (
              <Button variant="secondary" size="sm" onClick={clearAllFilters}>
                Clear Filters
              </Button>
            ) : (
              <div className="flex flex-col items-center gap-2">
                <Button
                  size="sm"
                  onClick={() => sampleMutation.mutate()}
                  disabled={sampleMutation.isPending}
                >
                  <Database className="h-4 w-4" />
                  {sampleMutation.isPending
                    ? "Loading Sample Dataset..."
                    : sampleMutation.isSuccess
                      ? "Sample Dataset Loaded Successfully"
                      : "Load Sample Dataset"}
                </Button>
                {sampleMutation.isError && (
                  <p className="text-xs text-rose-400">
                    {sampleMutation.error instanceof Error
                      ? sampleMutation.error.message
                      : "Could not load sample dataset. Ensure backend is updated and online."}
                  </p>
                )}
              </div>
            )
          }
        />
      ) : (
        <div className="space-y-6">
          {/* 8 Executive KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-8">
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Dataset Records</p>
                <p className="mt-1 text-2xl font-bold text-asterion-text">
                  {data.total_dataset_applications.toLocaleString()}
                </p>
                <p className="mt-0.5 text-[10px] text-asterion-muted">
                  Uploaded applications
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Total Predictions</p>
                <p className="mt-1 text-2xl font-bold text-asterion-text">
                  {data.total_applications.toLocaleString()}
                </p>
                <p className="mt-0.5 text-[10px] text-asterion-muted">
                  Matching current filters
                </p>
              </CardContent>
            </Card>
            <button
              type="button"
              className="text-left"
              onClick={() => {
                setRiskCategory((prev) => (prev === "low" ? "" : "low"));
                setPage(1);
              }}
            >
              <Card className="h-full transition-colors hover:border-emerald-500/40">
                <CardContent>
                  <p className="text-xs text-emerald-300">Low Risk</p>
                  <p className="mt-1 text-2xl font-bold text-emerald-400">
                    {data.low_risk_count.toLocaleString()}
                  </p>
                  <p className="mt-0.5 text-[10px] text-asterion-muted">
                    {pct(data.low_risk_count, data.total_applications)} of scored
                  </p>
                </CardContent>
              </Card>
            </button>
            <button
              type="button"
              className="text-left"
              onClick={() => {
                setRiskCategory((prev) => (prev === "medium" ? "" : "medium"));
                setPage(1);
              }}
            >
              <Card className="h-full transition-colors hover:border-amber-500/40">
                <CardContent>
                  <p className="text-xs text-amber-300">Medium Risk</p>
                  <p className="mt-1 text-2xl font-bold text-amber-400">
                    {data.medium_risk_count.toLocaleString()}
                  </p>
                  <p className="mt-0.5 text-[10px] text-asterion-muted">
                    {pct(data.medium_risk_count, data.total_applications)} of scored
                  </p>
                </CardContent>
              </Card>
            </button>
            <button
              type="button"
              className="text-left"
              onClick={() => {
                setRiskCategory((prev) => (prev === "high" ? "" : "high"));
                setPage(1);
              }}
            >
              <Card className="h-full transition-colors hover:border-rose-500/40">
                <CardContent>
                  <p className="text-xs text-rose-300">High Risk</p>
                  <p className="mt-1 text-2xl font-bold text-rose-400">
                    {data.high_risk_count.toLocaleString()}
                  </p>
                  <p className="mt-0.5 text-[10px] text-asterion-muted">
                    {pct(data.high_risk_count, data.total_applications)} of scored
                  </p>
                </CardContent>
              </Card>
            </button>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Avg Default Prob.</p>
                <p className="mt-1 text-2xl font-bold text-asterion-accent">
                  {data.avg_predicted_default_probability !== null
                    ? `${(data.avg_predicted_default_probability * 100).toFixed(1)}%`
                    : "—"}
                </p>
                <p className="mt-0.5 text-[10px] text-asterion-muted">
                  Model estimate
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Actual Default Rate</p>
                <p className="mt-1 text-2xl font-bold text-asterion-text">
                  {data.verified_default_rate !== null
                    ? `${(data.verified_default_rate * 100).toFixed(1)}%`
                    : "N/A"}
                </p>
                <p className="mt-0.5 text-[10px] text-asterion-muted">
                  {data.verified_outcome_count} verified labels
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Active Model</p>
                <p className="mt-1 truncate font-mono text-lg font-bold text-asterion-accent">
                  {data.active_model?.version ?? "None"}
                </p>
                <p className="mt-0.5 truncate text-[10px] text-asterion-muted">
                  {data.active_model?.model_name ?? "No model registered"}
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Row 1: Risk Distribution (Donut) + Monthly Application Volume */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h2 className="text-base font-semibold text-asterion-text">
                  Risk Distribution (Click Slice to Filter)
                </h2>
                <span className="text-[11px] text-asterion-muted">
                  n = {data.total_applications.toLocaleString()}
                </span>
              </CardHeader>
              <CardContent className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart margin={{ top: 8, right: 8, bottom: 8, left: 8 }}>
                    <Pie
                      data={data.risk_distribution}
                      dataKey="count"
                      nameKey="category"
                      cx="50%"
                      cy="45%"
                      innerRadius="46%"
                      outerRadius="74%"
                      paddingAngle={3}
                      isAnimationActive={false}
                      onClick={(entry: { category?: string }) => {
                        if (entry?.category) {
                          setRiskCategory((prev) =>
                            prev === entry.category ? "" : entry.category!
                          );
                          setPage(1);
                        }
                      }}
                    >
                      {data.risk_distribution.map((entry) => (
                        <Cell
                          key={entry.category}
                          cursor="pointer"
                          fill={RISK_COLORS[entry.category] ?? "#38BDF8"}
                        />
                      ))}
                    </Pie>
                    <Tooltip
                      content={<RiskDonutTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Legend
                      verticalAlign="bottom"
                      wrapperStyle={{ fontSize: "11px", color: "#E2E8F0", paddingTop: "8px" }}
                      formatter={(value) => {
                        const bucket = data.risk_distribution.find(
                          (b) => b.category === String(value)
                        );
                        return bucket
                          ? `${String(value).toUpperCase()} (${bucket.count} · ${bucket.percentage.toFixed(1)}%)`
                          : String(value).toUpperCase();
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h2 className="text-base font-semibold text-asterion-text">
                  Monthly Application Trend
                </h2>
                {data.monthly_trends.length < 2 && (
                  <span className="text-[11px] text-amber-300">
                    Limited history ({data.monthly_trends.length} month recorded)
                  </span>
                )}
              </CardHeader>
              <CardContent className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={data.monthly_trends}
                    margin={{ top: 10, right: 16, bottom: 8, left: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      content={<ChartTooltip labelPrefix="Month" />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Legend wrapperStyle={{ fontSize: "11px", color: "#E2E8F0" }} />
                    <Line
                      type="monotone"
                      dataKey="count"
                      stroke="#14B8A6"
                      strokeWidth={2}
                      dot={{ r: 4 }}
                      isAnimationActive={false}
                      name="Total Predictions"
                    />
                    <Line
                      type="monotone"
                      dataKey="high_risk_count"
                      stroke="#F43F5E"
                      strokeWidth={2}
                      dot={{ r: 4 }}
                      isAnimationActive={false}
                      name="High Risk"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Row 2: Default Probability Histogram + Loan Purpose Analysis */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Default Probability Distribution
                </h2>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.probability_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="label" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      content={<ChartTooltip labelPrefix="PD Bucket" />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar
                      dataKey="count"
                      name="Predictions"
                      fill="#38BDF8"
                      radius={[4, 4, 0, 0]}
                      isAnimationActive={false}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Loan Purpose Analysis (Click Bar to Filter)
                </h2>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.loan_purpose_analysis}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="category" stroke="#94A3B8" fontSize={10} />
                    <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      content={
                        <ChartTooltip
                          labelPrefix="Loan Purpose"
                          valueFormatter={(val, _name, row) => {
                            const avgPd = Number(row?.avg_probability ?? 0);
                            return `${Number(val).toLocaleString()} (Avg PD: ${(avgPd * 100).toFixed(1)}%)`;
                          }}
                        />
                      }
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#14B8A6"
                      radius={[4, 4, 0, 0]}
                      cursor="pointer"
                      isAnimationActive={false}
                      onClick={(entry: { category?: string }) => {
                        if (entry?.category) {
                          setLoanIntent((prev) =>
                            prev === entry.category ? "" : entry.category!
                          );
                          setPage(1);
                        }
                      }}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Row 3: Income vs Loan Amount Scatter + Home Ownership Breakdown */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h2 className="text-base font-semibold text-asterion-text">
                  Annual Income vs Loan Amount (₹)
                </h2>
                <span className="text-[11px] text-asterion-muted">
                  Latest {data.income_vs_loan_scatter.length} records
                </span>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis
                      type="number"
                      dataKey="person_income"
                      name="Income"
                      stroke="#94A3B8"
                      fontSize={10}
                      tickFormatter={(v: number) => `₹${Math.round(v / 1000)}k`}
                    />
                    <YAxis
                      type="number"
                      dataKey="loan_amnt"
                      name="Loan"
                      stroke="#94A3B8"
                      fontSize={10}
                      tickFormatter={(v: number) => `₹${Math.round(v / 1000)}k`}
                    />
                    <ZAxis range={[45, 45]} />
                    <Tooltip
                      content={
                        <ChartTooltip
                          valueFormatter={(val, name) =>
                            name === "Income" || name === "Loan"
                              ? `₹${Number(val).toLocaleString("en-IN")}`
                              : String(val)
                          }
                        />
                      }
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Legend />
                    {(["low", "medium", "high"] as const).map((tier) => (
                      <Scatter
                        key={tier}
                        name={`${tier.toUpperCase()} Risk`}
                        data={data.income_vs_loan_scatter.filter(
                          (pt) => pt.risk_category === tier
                        )}
                        fill={RISK_COLORS[tier]}
                        isAnimationActive={false}
                      />
                    ))}
                  </ScatterChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Risk by Home Ownership (Click Bar to Filter)
                </h2>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.home_ownership_analysis}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="category" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      content={
                        <ChartTooltip
                          labelPrefix="Home Ownership"
                          valueFormatter={(val, _name, row) => {
                            const avgPd = Number(row?.avg_probability ?? 0);
                            return `${Number(val).toLocaleString()} (Avg PD: ${(avgPd * 100).toFixed(1)}%)`;
                          }}
                        />
                      }
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#818CF8"
                      radius={[4, 4, 0, 0]}
                      cursor="pointer"
                      isAnimationActive={false}
                      onClick={(entry: { category?: string }) => {
                        if (entry?.category) {
                          setHomeOwnership((prev) =>
                            prev === entry.category ? "" : entry.category!
                          );
                          setPage(1);
                        }
                      }}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Row 4: Active Model Evaluation + Recent Predictions Table */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Active Model Evaluation
                </h2>
              </CardHeader>
              <CardContent>
                {data.active_model ? (
                  <div className="space-y-3 text-xs">
                    <div>
                      <p className="font-mono text-sm font-semibold text-asterion-accent">
                        {data.active_model.model_name} ({data.active_model.version})
                      </p>
                      <p className="mt-0.5 text-[11px] text-asterion-muted">
                        Split: {data.active_model.evaluation_split ?? "test"} | Dataset:{" "}
                        {data.active_model.evaluation_dataset ?? "credit_risk_v1"}
                      </p>
                      {data.active_model.evaluated_at && (
                        <p className="text-[11px] text-asterion-muted">
                          Evaluated:{" "}
                          {new Date(data.active_model.evaluated_at).toLocaleDateString()}
                        </p>
                      )}
                    </div>
                    <div className="grid grid-cols-2 gap-3 pt-1">
                      <div>
                        <span className="text-asterion-muted">ROC-AUC</span>
                        <p className="text-base font-bold text-asterion-text">
                          {data.active_model.roc_auc ?? "—"}
                        </p>
                      </div>
                      <div>
                        <span className="text-asterion-muted">PR-AUC</span>
                        <p className="text-base font-bold text-asterion-text">
                          {data.active_model.pr_auc ?? "—"}
                        </p>
                      </div>
                      <div>
                        <span className="text-asterion-muted">F1 Score</span>
                        <p className="text-base font-bold text-asterion-text">
                          {data.active_model.f1_score ?? "—"}
                        </p>
                      </div>
                      <div>
                        <span className="text-asterion-muted">Brier / ECE</span>
                        <p className="text-base font-bold text-asterion-text">
                          {data.active_model.brier_score ?? "—"}
                          {data.active_model.ece !== null &&
                          data.active_model.ece !== undefined
                            ? ` / ${data.active_model.ece}`
                            : ""}
                        </p>
                      </div>
                    </div>
                    <p className="border-t border-asterion-border pt-2 text-[11px] text-asterion-muted">
                      Evaluation metrics summarize held-out benchmark performance and do not guarantee future portfolio outcomes.
                    </p>
                  </div>
                ) : (
                  <p className="text-xs text-asterion-muted">
                    No active model registered.
                  </p>
                )}
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-asterion-text">
                    Recent Prediction Activity
                  </h2>
                  <p className="text-[11px] text-asterion-muted">
                    Showing {data.recent_predictions.length} of{" "}
                    {data.recent_total.toLocaleString()} matching predictions
                  </p>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <select
                    value={pageSize}
                    onChange={(e) => {
                      setPageSize(Number(e.target.value));
                      setPage(1);
                    }}
                    className="rounded border border-asterion-border bg-asterion-surface px-2 py-1 text-xs text-asterion-text"
                  >
                    <option value={10}>10 / page</option>
                    <option value={25}>25 / page</option>
                    <option value={50}>50 / page</option>
                  </select>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page <= 1}
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>
                  <span className="text-asterion-muted">
                    {page} / {totalPages}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    disabled={page >= totalPages}
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-asterion-border text-asterion-muted">
                        <th className="pb-2 font-medium">Prediction ID</th>
                        <th className="pb-2 font-medium">Loan</th>
                        <th className="pb-2 font-medium">Income</th>
                        <th className="pb-2 font-medium">Grade</th>
                        <th className="pb-2 font-medium">Est. Prob</th>
                        <th className="pb-2 font-medium">Risk</th>
                        <th className="pb-2 font-medium">Created At</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-asterion-border">
                      {data.recent_predictions.map((p) => (
                        <tr key={p.id} className="hover:bg-asterion-surface/40">
                          <td className="py-2 font-mono text-[11px] text-asterion-accent">
                            <Link
                              to={`/explainability?predictionId=${p.id}`}
                              title={p.id}
                              className="hover:underline"
                            >
                              {p.id.slice(0, 8)}…
                            </Link>
                          </td>
                          <td className="py-2 text-asterion-text">
                            {p.loan_amnt !== null
                              ? `₹${p.loan_amnt.toLocaleString("en-IN")}`
                              : "—"}
                          </td>
                          <td className="py-2 text-asterion-text">
                            {p.person_income !== null
                              ? `₹${p.person_income.toLocaleString("en-IN")}`
                              : "—"}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {p.loan_grade ?? "—"}
                          </td>
                          <td className="py-2 font-mono text-asterion-text">
                            {(p.default_probability * 100).toFixed(2)}%
                          </td>
                          <td className="py-2">
                            <Badge tone={p.risk_category}>
                              {p.risk_category.toUpperCase()}
                            </Badge>
                          </td>
                          <td className="py-2 text-asterion-muted">
                            {new Date(p.created_at).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
