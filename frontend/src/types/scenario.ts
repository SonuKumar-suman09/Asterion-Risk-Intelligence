import type { CreditApplicationInput, RiskCategory } from "./prediction";

export interface ScenarioCreatePayload {
  name: string;
  baseline_features: CreditApplicationInput;
  modified_features: CreditApplicationInput;
}

export interface ScenarioRecord {
  id: string;
  user_id: string;
  model_version_id: string;
  model_name: string;
  model_version: string;
  name: string;
  baseline_features: CreditApplicationInput;
  modified_features: CreditApplicationInput;
  baseline_probability: number;
  modified_probability: number;
  probability_delta: number;
  baseline_risk_category: RiskCategory;
  modified_risk_category: RiskCategory;
  created_at: string;
  disclaimer: string;
}
