import { apiRequest } from "./apiClient";
import type {
  DriftResponse,
  ModelVersion,
  MonitoringOverview,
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
};
