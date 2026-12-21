export interface FeatureContribution {
  feature: string;
  shap_value: number;
  abs_shap: number;
  direction: "increases_risk" | "decreases_risk" | "neutral";
}

export interface LocalExplanation {
  prediction_id: string;
  model_name: string;
  model_version: string;
  default_probability: number;
  risk_category: string;
  base_value: number;
  contributions: FeatureContribution[];
  top_risk_increasing: FeatureContribution[];
  top_risk_decreasing: FeatureContribution[];
  created_at: string;
  disclaimer: string;
}

export interface GlobalImportanceItem {
  feature: string;
  mean_abs_shap: number;
}

export interface GlobalExplanation {
  model_name: string;
  model_version: string;
  sample_size: number;
  features: GlobalImportanceItem[];
  disclaimer: string;
}
