import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FilterX } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ChartTooltip } from "@/components/ui/ChartTooltip";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { analyticsService } from "@/services/analyticsService";
import { datasetService } from "@/services/datasetService";

export function PortfolioAnalyticsPage() {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [datasetId, setDatasetId] = useState("");

  const filters = {
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
    risk_category: riskCategory || undefined,
    dataset_id: datasetId || undefined,
  };

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetService.list(),
  });

  const invalidDates = Boolean(dateFrom && dateTo && dateFrom > dateTo);
  const hasFilters = Boolean(dateFrom || dateTo || riskCategory || datasetId);

  const portfolioQuery = useQuery({
    queryKey: ["analytics-portfolio", filters],
    queryFn: () => analyticsService.getPortfolio(filters),
    enabled: !invalidDates,
  });

  const data = portfolioQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            Portfolio Analytics
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Interactive distributions, loan grade segmentation, and correlation analysis from real records.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => void analyticsService.downloadCsv(filters)}
          disabled={!data?.total_records}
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
          <div>
            <label className="block text-xs text-asterion-muted">Dataset</label>
            <select
              value={datasetId}
              onChange={(e) => setDatasetId(e.target.value)}
              className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            >
              <option value="">All Datasets &amp; Single</option>
              {datasetsQuery.data?.map((ds) => (
                <option key={ds.id} value={ds.id}>
                  {ds.name}
                </option>
              ))}
            </select>
          </div>
          {hasFilters && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setDateFrom("");
                setDateTo("");
                setRiskCategory("");
                setDatasetId("");
              }}
            >
              <FilterX className="h-4 w-4" />
              Clear Filters
            </Button>
          )}
          {data && !invalidDates && (
            <span className="ml-auto text-xs text-asterion-muted">
              {data.total_records.toLocaleString()} records in segment
            </span>
          )}
        </CardContent>
      </Card>

      {invalidDates ? (
        <p className="text-xs text-rose-400">
          Invalid date range: &ldquo;From Date&rdquo; cannot be later than &ldquo;To Date&rdquo;.
        </p>
      ) : portfolioQuery.isLoading ? (
        <LoadingState label="Aggregating portfolio analytics..." />
      ) : !data || data.total_records === 0 ? (
        <EmptyState
          title="No portfolio records match the selected filters"
          description="Score a batch dataset or individual applications in Credit Assessment to explore portfolio distributions."
        />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <h2 className="text-sm font-semibold text-asterion-text">
                  Income Distribution (₹)
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.income_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="label" stroke="#94A3B8" fontSize={10} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="count" fill="#38BDF8" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-sm font-semibold text-asterion-text">
                  Loan Amount Distribution (₹)
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.loan_amount_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="label" stroke="#94A3B8" fontSize={10} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="count" fill="#14B8A6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-sm font-semibold text-asterion-text">
                  Interest Rate Distribution (%)
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.interest_rate_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="label" stroke="#94A3B8" fontSize={10} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="count" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-sm font-semibold text-asterion-text">
                  Loan Grade Segmentation
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.loan_grade_analysis}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="category" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip
                      content={<ChartTooltip />}
                      wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                      allowEscapeViewBox={{ x: false, y: false }}
                    />
                    <Bar dataKey="count" fill="#14B8A6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {data.correlation_matrix.length > 0 && (
            <Card>
              <CardHeader>
                <h2 className="text-sm font-semibold text-asterion-text">
                  Numeric Feature Correlation Matrix
                </h2>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Feature</th>
                      {data.correlation_matrix.map((col) => (
                        <th key={col.feature} className="pb-2 font-mono font-medium">
                          {col.feature}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {data.correlation_matrix.map((row) => (
                      <tr key={row.feature}>
                        <td className="py-2 font-mono text-asterion-accent">
                          {row.feature}
                        </td>
                        {data.correlation_matrix.map((col) => (
                          <td key={col.feature} className="py-2 font-mono text-asterion-text">
                            {row.correlations[col.feature]?.toFixed(2) ?? "—"}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
