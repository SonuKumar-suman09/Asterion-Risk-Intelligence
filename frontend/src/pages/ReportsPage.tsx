import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FileText,
  FilterX,
  X,
} from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiRequest, getStoredToken } from "@/services/apiClient";
import { analyticsService } from "@/services/analyticsService";
import { useAuth } from "@/context/AuthContext";
import type { OverviewAnalytics } from "@/types/analytics";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

interface AuditLogEntry {
  id: string;
  user_id: string | null;
  user_email: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

interface AuditLogPage {
  items: AuditLogEntry[];
  total: number;
  page: number;
  page_size: number;
  available_actions: string[];
  available_resources: string[];
}

export function ReportsPage() {
  const { user } = useAuth();

  // Shared reporting filters (PDF, CSV, and Report Summary)
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [statusMessage, setStatusMessage] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [downloadingCsv, setDownloadingCsv] = useState(false);

  // Admin audit log filters
  const [auditSearch, setAuditSearch] = useState("");
  const [auditAction, setAuditAction] = useState("");
  const [auditResource, setAuditResource] = useState("");
  const [auditDateFrom, setAuditDateFrom] = useState("");
  const [auditDateTo, setAuditDateTo] = useState("");
  const [auditPage, setAuditPage] = useState(1);
  const [selectedLog, setSelectedLog] = useState<AuditLogEntry | null>(null);

  const invalidReportDates = Boolean(dateFrom && dateTo && dateFrom > dateTo);
  const invalidAuditDates = Boolean(
    auditDateFrom && auditDateTo && auditDateFrom > auditDateTo
  );

  const reportParams = new URLSearchParams();
  if (dateFrom) reportParams.set("date_from", dateFrom);
  if (dateTo) reportParams.set("date_to", dateTo);
  if (riskCategory) reportParams.set("risk_category", riskCategory);
  const reportQs = reportParams.toString() ? `?${reportParams.toString()}` : "";

  const reportSummaryQuery = useQuery({
    queryKey: ["report-overview-summary", dateFrom, dateTo, riskCategory],
    queryFn: () =>
      apiRequest<OverviewAnalytics>(`/reports/overview${reportQs}`),
    enabled: !invalidReportDates,
  });

  const auditParams = new URLSearchParams();
  if (auditSearch.trim()) auditParams.set("search", auditSearch.trim());
  if (auditAction) auditParams.set("action", auditAction);
  if (auditResource) auditParams.set("resource_type", auditResource);
  if (auditDateFrom) auditParams.set("date_from", auditDateFrom);
  if (auditDateTo) auditParams.set("date_to", auditDateTo);
  auditParams.set("page", String(auditPage));
  auditParams.set("page_size", "20");

  const auditQuery = useQuery({
    queryKey: [
      "audit-logs",
      auditSearch,
      auditAction,
      auditResource,
      auditDateFrom,
      auditDateTo,
      auditPage,
    ],
    queryFn: () =>
      apiRequest<AuditLogPage>(`/audit-logs?${auditParams.toString()}`),
    enabled: user?.role === "admin" && !invalidAuditDates,
  });

  const handleDownloadPdf = async () => {
    setStatusMessage(null);
    setDownloadingPdf(true);
    try {
      const token = getStoredToken();
      const res = await fetch(`${API_BASE_URL}/reports/overview.pdf${reportQs}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        throw new Error(`PDF export failed (HTTP ${res.status}).`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "asterion_risk_report.pdf";
      a.click();
      URL.revokeObjectURL(url);
      setStatusMessage({
        type: "success",
        text: "Executive Risk Summary PDF downloaded.",
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: err instanceof Error ? err.message : "Failed to download PDF.",
      });
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleDownloadCsv = async () => {
    setStatusMessage(null);
    setDownloadingCsv(true);
    try {
      await analyticsService.downloadCsv({
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        risk_category: riskCategory || undefined,
      });
      setStatusMessage({
        type: "success",
        text: "Prediction History CSV downloaded.",
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: err instanceof Error ? err.message : "Failed to export CSV.",
      });
    } finally {
      setDownloadingCsv(false);
    }
  };

  const summary = reportSummaryQuery.data;
  const auditTotalPages = auditQuery.data
    ? Math.max(1, Math.ceil(auditQuery.data.total / auditQuery.data.page_size))
    : 1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Reports &amp; Governance
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Generate filtered executive PDF summaries, export prediction histories, and inspect append-only administrative audit logs.
        </p>
      </div>

      {/* Reporting Period & Filter Controls */}
      <Card>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <label className="block text-xs text-asterion-muted">
                Reporting From
              </label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              />
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">
                Reporting To
              </label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
              />
            </div>
            <div>
              <label className="block text-xs text-asterion-muted">
                Risk Tier
              </label>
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
            {(dateFrom || dateTo || riskCategory) && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setDateFrom("");
                  setDateTo("");
                  setRiskCategory("");
                }}
              >
                <FilterX className="h-4 w-4" />
                Clear Filters
              </Button>
            )}
          </div>
          {invalidReportDates && (
            <p className="text-xs text-rose-400">
              Invalid reporting period: &ldquo;Reporting From&rdquo; cannot be after &ldquo;Reporting To&rdquo;.
            </p>
          )}
          {statusMessage && (
            <p
              className={`text-xs ${
                statusMessage.type === "success"
                  ? "text-emerald-400"
                  : "text-rose-400"
              }`}
            >
              {statusMessage.text}
            </p>
          )}
        </CardContent>
      </Card>

      {/* Export Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Executive Risk Summary (PDF)
            </h2>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-md text-xs text-asterion-muted">
              Multi-page governance PDF with portfolio totals, risk tier chart, active model evaluation metrics, and statistical disclaimers.
            </p>
            <Button
              size="sm"
              onClick={() => void handleDownloadPdf()}
              disabled={invalidReportDates || downloadingPdf}
            >
              <FileText className="h-4 w-4" />
              {downloadingPdf ? "Generating..." : "Download PDF"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Prediction History Export (CSV)
            </h2>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-md text-xs text-asterion-muted">
              Formula-safe CSV of accessible predictions including model name, version, input features, estimated probability, and verified outcomes.
            </p>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void handleDownloadCsv()}
              disabled={invalidReportDates || downloadingCsv}
            >
              <Download className="h-4 w-4" />
              {downloadingCsv ? "Exporting..." : "Export CSV"}
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Compact Report Statistics Preview */}
      {!invalidReportDates && summary && (
        <Card>
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-asterion-text">
              Report Scope Snapshot
            </h2>
            <span className="font-mono text-[11px] text-asterion-accent">
              {summary.active_model
                ? `${summary.active_model.model_name} (${summary.active_model.version})`
                : "No active model"}
            </span>
          </CardHeader>
          <CardContent className="grid gap-4 text-xs sm:grid-cols-3 lg:grid-cols-6">
            <div>
              <span className="text-asterion-muted">Predictions in Scope</span>
              <p className="mt-0.5 text-base font-bold text-asterion-text">
                {summary.total_applications.toLocaleString()}
              </p>
            </div>
            <div>
              <span className="text-emerald-300">Low Risk</span>
              <p className="mt-0.5 text-base font-bold text-emerald-400">
                {summary.low_risk_count.toLocaleString()}
              </p>
            </div>
            <div>
              <span className="text-amber-300">Medium Risk</span>
              <p className="mt-0.5 text-base font-bold text-amber-400">
                {summary.medium_risk_count.toLocaleString()}
              </p>
            </div>
            <div>
              <span className="text-rose-300">High Risk</span>
              <p className="mt-0.5 text-base font-bold text-rose-400">
                {summary.high_risk_count.toLocaleString()}
              </p>
            </div>
            <div>
              <span className="text-asterion-muted">Avg Est. Default</span>
              <p className="mt-0.5 text-base font-bold text-asterion-accent">
                {summary.avg_predicted_default_probability !== null
                  ? `${(summary.avg_predicted_default_probability * 100).toFixed(2)}%`
                  : "N/A"}
              </p>
            </div>
            <div>
              <span className="text-asterion-muted">Verified Default Rate</span>
              <p className="mt-0.5 text-base font-bold text-asterion-text">
                {summary.verified_default_rate !== null
                  ? `${(summary.verified_default_rate * 100).toFixed(2)}% (${summary.verified_outcome_count})`
                  : `N/A (${summary.verified_outcome_count})`}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* System Audit Logs (Admin Only) */}
      {user?.role === "admin" && (
        <Card>
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-asterion-text">
                System Audit Logs (Admin)
              </h2>
              <p className="text-[11px] text-asterion-muted">
                Append-only security and governance events restricted to administrator accounts.
              </p>
            </div>
            {auditQuery.data && (
              <div className="flex items-center gap-2 text-xs">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setAuditPage((p) => Math.max(1, p - 1))}
                  disabled={auditPage <= 1}
                >
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <span className="text-asterion-muted">
                  {auditPage} / {auditTotalPages} ({auditQuery.data.total} events)
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() =>
                    setAuditPage((p) => Math.min(auditTotalPages, p + 1))
                  }
                  disabled={auditPage >= auditTotalPages}
                >
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            )}
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Audit Filters */}
            <div className="flex flex-wrap items-end gap-3">
              <div>
                <label className="block text-xs text-asterion-muted">
                  Search User / Action
                </label>
                <input
                  type="text"
                  placeholder="Email, action, resource..."
                  value={auditSearch}
                  onChange={(e) => {
                    setAuditSearch(e.target.value);
                    setAuditPage(1);
                  }}
                  className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                />
              </div>
              <div>
                <label className="block text-xs text-asterion-muted">
                  Action
                </label>
                <select
                  value={auditAction}
                  onChange={(e) => {
                    setAuditAction(e.target.value);
                    setAuditPage(1);
                  }}
                  className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                >
                  <option value="">All Actions</option>
                  {auditQuery.data?.available_actions.map((act) => (
                    <option key={act} value={act}>
                      {act}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs text-asterion-muted">
                  Resource
                </label>
                <select
                  value={auditResource}
                  onChange={(e) => {
                    setAuditResource(e.target.value);
                    setAuditPage(1);
                  }}
                  className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                >
                  <option value="">All Resources</option>
                  {auditQuery.data?.available_resources.map((res) => (
                    <option key={res} value={res}>
                      {res}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs text-asterion-muted">From</label>
                <input
                  type="date"
                  value={auditDateFrom}
                  onChange={(e) => {
                    setAuditDateFrom(e.target.value);
                    setAuditPage(1);
                  }}
                  className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                />
              </div>
              <div>
                <label className="block text-xs text-asterion-muted">To</label>
                <input
                  type="date"
                  value={auditDateTo}
                  onChange={(e) => {
                    setAuditDateTo(e.target.value);
                    setAuditPage(1);
                  }}
                  className="mt-1 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
                />
              </div>
            </div>

            {invalidAuditDates ? (
              <p className="text-xs text-rose-400">
                Invalid audit log date range.
              </p>
            ) : auditQuery.isLoading ? (
              <LoadingState label="Loading audit trail..." />
            ) : auditQuery.isError ? (
              <ErrorState
                message="Could not load audit logs."
                onRetry={() => void auditQuery.refetch()}
              />
            ) : !auditQuery.data || auditQuery.data.items.length === 0 ? (
              <EmptyState
                title="No audit events match your filters"
                description="Try clearing search or date filters to view recorded governance events."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Timestamp</th>
                      <th className="pb-2 font-medium">User</th>
                      <th className="pb-2 font-medium">Action</th>
                      <th className="pb-2 font-medium">Resource</th>
                      <th className="pb-2 font-medium">Details</th>
                      <th className="pb-2 font-medium text-right">Inspect</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {auditQuery.data.items.map((log) => (
                      <tr key={log.id} className="hover:bg-asterion-surface/40">
                        <td className="py-2 text-asterion-muted">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="py-2 font-mono text-[11px] text-asterion-text">
                          {log.user_email ?? "System"}
                        </td>
                        <td className="py-2">
                          <Badge tone="teal">{log.action}</Badge>
                        </td>
                        <td className="py-2 font-mono text-asterion-text">
                          {log.resource_type}
                        </td>
                        <td className="py-2.5 text-asterion-muted">
                          {Object.keys(log.details).length === 0 ? (
                            <span>—</span>
                          ) : (
                            <div className="flex flex-wrap gap-1.5">
                              {Object.entries(log.details)
                                .slice(0, 3)
                                .map(([k, v]) => (
                                  <span
                                    key={k}
                                    className="rounded border border-asterion-border bg-asterion-bg px-2 py-0.5 font-mono text-[11px] text-asterion-text"
                                  >
                                    <span className="text-asterion-muted">
                                      {k}:
                                    </span>{" "}
                                    {String(v)}
                                  </span>
                                ))}
                            </div>
                          )}
                        </td>
                        <td className="py-2 text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setSelectedLog(log)}
                          >
                            <Eye className="h-3.5 w-3.5" />
                            View
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Detailed Audit Event Modal */}
      {selectedLog && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg rounded-xl border border-asterion-border bg-asterion-card p-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-asterion-border pb-3">
              <h3 className="text-base font-semibold text-asterion-text">
                Audit Event Detail
              </h3>
              <button
                type="button"
                onClick={() => setSelectedLog(null)}
                className="rounded p-1 text-asterion-muted hover:bg-asterion-surface hover:text-asterion-text"
                aria-label="Close modal"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 space-y-2 text-xs">
              <p>
                <span className="text-asterion-muted">Event ID: </span>
                <span className="font-mono text-asterion-text">{selectedLog.id}</span>
              </p>
              <p>
                <span className="text-asterion-muted">Timestamp: </span>
                <span className="text-asterion-text">
                  {new Date(selectedLog.created_at).toLocaleString()}
                </span>
              </p>
              <p>
                <span className="text-asterion-muted">User: </span>
                <span className="font-mono text-asterion-text">
                  {selectedLog.user_email ?? "System"}
                </span>
              </p>
              <p>
                <span className="text-asterion-muted">Action: </span>
                <Badge tone="teal">{selectedLog.action}</Badge>
              </p>
              <p>
                <span className="text-asterion-muted">Resource: </span>
                <span className="font-mono text-asterion-text">
                  {selectedLog.resource_type}
                  {selectedLog.resource_id ? ` (${selectedLog.resource_id})` : ""}
                </span>
              </p>
              <p>
                <span className="text-asterion-muted">IP Address: </span>
                <span className="font-mono text-asterion-text">
                  {selectedLog.ip_address ?? "—"}
                </span>
              </p>
              <div>
                <span className="text-asterion-muted">Payload:</span>
                <pre className="mt-1 max-h-48 overflow-auto rounded-lg border border-asterion-border bg-asterion-bg p-3 font-mono text-[11px] text-asterion-text">
                  {JSON.stringify(selectedLog.details, null, 2)}
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
