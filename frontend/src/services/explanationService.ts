import { apiRequest } from "./apiClient";
import type { GlobalExplanation, LocalExplanation } from "@/types/explanation";

export const explanationService = {
  getGlobalImportance(sampleSize = 200) {
    return apiRequest<GlobalExplanation>(
      `/explanations/global/importance?sample_size=${sampleSize}`
    );
  },

  getLocal(predictionId: string) {
    return apiRequest<LocalExplanation>(`/explanations/${predictionId}`);
  },
};
