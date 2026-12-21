import { apiRequest } from "./apiClient";
import type {
  BatchPredictionResult,
  CreditApplicationInput,
  PredictionRecord,
  RiskCategory,
} from "@/types/prediction";

export const predictionService = {
  predictSingle(payload: CreditApplicationInput) {
    return apiRequest<PredictionRecord>("/predictions/single", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  predictBatch(datasetId: string) {
    return apiRequest<BatchPredictionResult>("/predictions/batch", {
      method: "POST",
      body: JSON.stringify({ dataset_id: datasetId }),
    });
  },

  list(params?: { risk_category?: RiskCategory | ""; limit?: number }) {
    const search = new URLSearchParams();
    if (params?.risk_category) search.set("risk_category", params.risk_category);
    if (params?.limit) search.set("limit", String(params.limit));
    const qs = search.toString();
    return apiRequest<PredictionRecord[]>(`/predictions${qs ? `?${qs}` : ""}`);
  },

  updateOutcome(predictionId: string, actualDefault: boolean) {
    return apiRequest<PredictionRecord>(
      `/predictions/${predictionId}/outcome`,
      {
        method: "PATCH",
        body: JSON.stringify({ actual_default: actualDefault }),
      }
    );
  },
};
