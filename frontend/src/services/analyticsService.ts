import { apiRequest, getStoredToken } from "./apiClient";
import type { OverviewAnalytics, PortfolioAnalytics } from "@/types/analytics";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export interface AnalyticsFilterParams {
  date_from?: string;
  date_to?: string;
  risk_category?: string;
  loan_intent?: string;
  home_ownership?: string;
  dataset_id?: string;
  page?: number;
  page_size?: number;
}

function buildQueryString(filters?: AnalyticsFilterParams): string {
  const params = new URLSearchParams();
  if (filters?.date_from) params.set("date_from", filters.date_from);
  if (filters?.date_to) params.set("date_to", filters.date_to);
  if (filters?.risk_category) params.set("risk_category", filters.risk_category);
  if (filters?.loan_intent) params.set("loan_intent", filters.loan_intent);
  if (filters?.home_ownership) params.set("home_ownership", filters.home_ownership);
  if (filters?.dataset_id) params.set("dataset_id", filters.dataset_id);
  if (filters?.page) params.set("page", String(filters.page));
  if (filters?.page_size) params.set("page_size", String(filters.page_size));
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export const analyticsService = {
  getOverview(filters?: AnalyticsFilterParams) {
    return apiRequest<OverviewAnalytics>(
      `/analytics/overview${buildQueryString(filters)}`
    );
  },

  getPortfolio(filters?: AnalyticsFilterParams) {
    return apiRequest<PortfolioAnalytics>(
      `/analytics/portfolio${buildQueryString(filters)}`
    );
  },

  async downloadCsv(filters?: AnalyticsFilterParams): Promise<void> {
    const token = getStoredToken();
    const res = await fetch(
      `${API_BASE_URL}/analytics/export.csv${buildQueryString(filters)}`,
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) throw new Error("Failed to export CSV.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "asterion_predictions_export.csv";
    a.click();
    URL.revokeObjectURL(url);
  },
};
