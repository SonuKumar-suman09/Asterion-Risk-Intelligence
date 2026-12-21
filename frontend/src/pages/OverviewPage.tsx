import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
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
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { analyticsService } from "@/services/analyticsService";

const RISK_COLORS: Record<string, string> = {
  low: "#10B981",
  medium: "#F59E0B",
  high: "#F43F5E",
};

export function OverviewPage() {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [riskCategory, setRiskCategory] = useState("");

  const filters = {
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
    risk_category: riskCategory || undefined,
  };

  const overviewQuery = useQuery({
    queryKey: ["analytics-overview", filters],
    queryFn: () => analyticsService.getOverview(filters),
  });

  const data = overviewQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            Executive Overview
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Live portfolio risk metrics, application trends, and verified model performance.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => void analyticsService.downloadCsv(filters)}
          disabled={!data?.total_applications}
        >
          <Download className="h-4 w-4" />
          Export CSV
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="flex flex-wrap items-end gap-4">
          <div>
            <label className="block text-xs text-asterion-muted">From Date</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            />
          </div>
          <div>
            <label className="block text-xs text-asterion-muted">To Date</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            />
          </div>
          <div>
            <label className="block text-xs text-asterion-muted">Risk Tier</label>
            <select
              value={riskCategory}
              onChange={(e) => setRiskCategory(e.target.value)}
              className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            >
              <option value="">All Tiers</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {overviewQuery.isLoading ? (
        <LoadingState label="Computing executive analytics..." />
      ) : overviewQuery.isError ? (
        <ErrorState
          message="Could not load executive overview analytics."
          onRetry={() => void overviewQuery.refetch()}
        />
      ) : !data || data.total_applications === 0 ? (
        <EmptyState
          title="No scored applications found"
          description="Upload a dataset or score applications in Credit Assessment to populate live Executive Overview metrics."
        />
      ) : (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Total Analysed</p>
                <p className="mt-1 text-2xl font-bold text-asterion-text">
                  {data.total_applications.toLocaleString()}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-rose-300">High Risk</p>
                <p className="mt-1 text-2xl font-bold text-rose-400">
                  {data.high_risk_count.toLocaleString()}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-amber-300">Medium Risk</p>
                <p className="mt-1 text-2xl font-bold text-amber-400">
                  {data.medium_risk_count.toLocaleString()}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-emerald-300">Low Risk</p>
                <p className="mt-1 text-2xl font-bold text-emerald-400">
                  {data.low_risk_count.toLocaleString()}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">Avg Est. Default</p>
                <p className="mt-1 text-2xl font-bold text-asterion-accent">
                  {data.avg_predicted_default_probability !== null
                    ? `${(data.avg_predicted_default_probability * 100).toFixed(1)}%`
                    : "—"}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <p className="text-xs text-asterion-muted">
                  Actual Default Rate
                </p>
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
          </div>

          {/* Charts Row */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Monthly Application Volume
                </h2>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.monthly_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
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
                      dataKey="count"
                      stroke="#14B8A6"
                      strokeWidth={2}
                      name="Applications"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Risk Distribution
                </h2>
              </CardHeader>
              <CardContent className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.risk_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="category" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#111827",
                        borderColor: "#1E293B",
                        color: "#F8FAFC",
                      }}
                    />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {data.risk_distribution.map((entry) => (
                        <Cell
                          key={entry.category}
                          fill={RISK_COLORS[entry.category] ?? "#38BDF8"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Active Model + Recent Predictions */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Active Model Performance
                </h2>
              </CardHeader>
              <CardContent>
                {data.active_model ? (
                  <div className="space-y-2 text-xs">
                    <p className="font-mono text-sm text-asterion-accent">
                      {data.active_model.model_name} ({data.active_model.version})
                    </p>
                    <div className="grid grid-cols-2 gap-2 pt-2">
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
                        <span className="text-asterion-muted">Brier Score</span>
                        <p className="text-base font-bold text-asterion-text">
                          {data.active_model.brier_score ?? "—"}
                        </p>
                      </div>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-asterion-muted">
                    No active model registered.
                  </p>
                )}
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader>
                <h2 className="text-base font-semibold text-asterion-text">
                  Recent Predictions
                </h2>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-asterion-border text-asterion-muted">
                        <th className="pb-2 font-medium">Loan</th>
                        <th className="pb-2 font-medium">Income</th>
                        <th className="pb-2 font-medium">Grade</th>
                        <th className="pb-2 font-medium">Est. Prob</th>
                        <th className="pb-2 font-medium">Risk</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-asterion-border">
                      {data.recent_predictions.map((p) => (
                        <tr key={p.id}>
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
