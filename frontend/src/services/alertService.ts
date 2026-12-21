import { apiRequest } from "./apiClient";
import type {
  AlertRecord,
  AlertSeverity,
  AlertStatus,
  AnomalyScanResponse,
} from "@/types/alert";

export const alertService = {
  scan(payload: { dataset_id?: string | null; contamination?: number }) {
    return apiRequest<AnomalyScanResponse>("/alerts/scan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  list(params?: { severity?: AlertSeverity | ""; status?: AlertStatus | "" }) {
    const search = new URLSearchParams();
    if (params?.severity) search.set("severity", params.severity);
    if (params?.status) search.set("status", params.status);
    const qs = search.toString();
    return apiRequest<AlertRecord[]>(`/alerts${qs ? `?${qs}` : ""}`);
  },

  review(
    alertId: string,
    payload: { status: "reviewed" | "dismissed"; review_notes?: string }
  ) {
    return apiRequest<AlertRecord>(`/alerts/${alertId}/review`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
