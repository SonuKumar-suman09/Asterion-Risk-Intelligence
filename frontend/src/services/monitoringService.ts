import { apiRequest } from "./apiClient";
import type {
  CostOptimizationResponse,
  DriftResponse,
  ModelVersion,
  MonitoringOverview,
  MonitoringSnapshot,
} from "@/types/monitoring";

export const monitoringService = {
  getOverview() {
    return apiRequest<MonitoringOverview>("/monitoring/overview");
  },

  getDrift() {
    return apiRequest<DriftResponse>("/monitoring/drift");
  },

  activateModel(modelId: string) {
    return apiRequest<ModelVersion>(`/models/${modelId}/activate`, {
      method: "POST",
    });
  },

  optimizeCost(payload: { cost_fp_inr: number; cost_fn_inr: number }) {
    return apiRequest<CostOptimizationResponse>("/monitoring/cost-optimization", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  captureSnapshot() {
    return apiRequest<MonitoringSnapshot>("/monitoring/snapshots", {
      method: "POST",
    });
  },

  listSnapshots() {
    return apiRequest<MonitoringSnapshot[]>("/monitoring/snapshots");
  },
};
