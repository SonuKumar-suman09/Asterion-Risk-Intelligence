import { useQuery } from "@tanstack/react-query";
import { Download, FileText } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { LoadingState } from "@/components/ui/StateViews";
import { apiRequest, getStoredToken } from "@/services/apiClient";
import { analyticsService } from "@/services/analyticsService";
import { useAuth } from "@/context/AuthContext";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

interface AuditLogEntry {
  id: string;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export function ReportsPage() {
  const { user } = useAuth();

  const auditQuery = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiRequest<AuditLogEntry[]>("/audit-logs?limit=50"),
    enabled: user?.role === "admin",
  });

  const handleDownloadPdf = async () => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE_URL}/reports/overview.pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "asterion_risk_report.pdf";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Reports &amp; Governance
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Export executive PDF risk summaries, prediction CSVs, and inspect immutable audit logs.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Executive Risk Summary (PDF)
            </h2>
          </CardHeader>
          <CardContent className="flex items-center justify-between gap-4">
            <p className="text-xs text-asterion-muted">
              Generates a live PDF report from PostgreSQL portfolio counts, risk tiers, and active model metrics.
            </p>
            <Button size="sm" onClick={() => void handleDownloadPdf()}>
              <FileText className="h-4 w-4" />
              Download PDF
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Prediction History Export (CSV)
            </h2>
          </CardHeader>
          <CardContent className="flex items-center justify-between gap-4">
            <p className="text-xs text-asterion-muted">
              Downloads all accessible prediction records with input features, probabilities, and verified outcomes.
            </p>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void analyticsService.downloadCsv()}
            >
              <Download className="h-4 w-4" />
              Export CSV
            </Button>
          </CardContent>
        </Card>
      </div>

      {user?.role === "admin" && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              System Audit Logs (Admin)
            </h2>
          </CardHeader>
          <CardContent>
            {auditQuery.isLoading ? (
              <LoadingState label="Loading audit trail..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Timestamp</th>
                      <th className="pb-2 font-medium">Action</th>
                      <th className="pb-2 font-medium">Resource</th>
                      <th className="pb-2 font-medium">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {auditQuery.data?.map((log) => (
                      <tr key={log.id}>
                        <td className="py-2 text-asterion-muted">
                          {new Date(log.created_at).toLocaleString()}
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
                              {Object.entries(log.details).map(([k, v]) => (
                                <span
                                  key={k}
                                  className="rounded border border-asterion-border bg-asterion-bg px-2 py-0.5 font-mono text-[11px] text-asterion-text"
                                >
                                  <span className="text-asterion-muted">{k}:</span>{" "}
                                  {String(v)}
                                </span>
                              ))}
                            </div>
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
      )}
    </div>
  );
}
