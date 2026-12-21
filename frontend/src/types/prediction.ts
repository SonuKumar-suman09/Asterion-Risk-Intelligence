export type RiskCategory = "low" | "medium" | "high";

export interface CreditApplicationInput {
  person_age: number;
  person_income: number;
  person_home_ownership: "RENT" | "OWN" | "MORTGAGE" | "OTHER";
  person_emp_length: number;
  loan_intent:
    | "EDUCATION"
    | "MEDICAL"
    | "VENTURE"
    | "PERSONAL"
    | "DEBTCONSOLIDATION"
    | "HOMEIMPROVEMENT";
  loan_grade: "A" | "B" | "C" | "D" | "E" | "F" | "G";
  loan_amnt: number;
  loan_int_rate: number;
  loan_percent_income: number;
  cb_person_default_on_file: "Y" | "N";
  cb_person_cred_hist_length: number;
}

export interface PredictionRecord {
  id: string;
  user_id: string;
  dataset_id: string | null;
  model_version_id: string;
  model_name: string;
  model_version: string;
  input_features: CreditApplicationInput;
  default_probability: number;
  risk_category: RiskCategory;
  actual_default: boolean | null;
  created_at: string;
  estimate_disclaimer: string;
}

export interface BatchPredictionResult {
  dataset_id: string;
  processed_count: number;
  risk_breakdown: Record<RiskCategory, number>;
  model_name: string;
  model_version: string;
}
