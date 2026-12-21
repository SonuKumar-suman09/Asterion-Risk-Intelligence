import { apiRequest } from "./apiClient";
import type { ScenarioCreatePayload, ScenarioRecord } from "@/types/scenario";

export const scenarioService = {
  simulate(payload: ScenarioCreatePayload) {
    return apiRequest<ScenarioRecord>("/scenarios", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  list() {
    return apiRequest<ScenarioRecord[]>("/scenarios");
  },
};
