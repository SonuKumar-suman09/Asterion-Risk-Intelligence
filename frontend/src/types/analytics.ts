export interface RiskBucket {
  category: string;
  count: number;
  percentage: number;
}

export interface MonthlyTrendPoint {
  month: string;
  count: number;
  avg_probability: number;
  high_risk_count: number;
}

export interface ActiveModelSummary {
  model_name: string;
  version: string;
  roc_auc: number | null;
  pr_auc: number | null;
  f1_score: number | null;
  brier_score: number | null;
  ece?: number | null;
  evaluation_split?: string | null;
  evaluated_at?: string | null;
  evaluation_dataset?: string | null;
}

export interface ScatterPoint {
  person_income: number;
  loan_amnt: number;
  default_probability: number;
  risk_category: "low" | "medium" | "high";
  loan_grade: string | null;
}

export interface RecentPredictionItem {
  id: string;
  default_probability: number;
  risk_category: "low" | "medium" | "high";
  actual_default: boolean | null;
  loan_amnt: number | null;
  person_income: number | null;
  loan_grade: string | null;
  created_at: string;
}

export interface OverviewAnalytics {
  total_applications: number;
  total_dataset_applications: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  avg_predicted_default_probability: number | null;
  verified_outcome_count: number;
  verified_default_rate: number | null;
  risk_distribution: RiskBucket[];
  monthly_trends: MonthlyTrendPoint[];
  probability_distribution: HistogramBin[];
  loan_purpose_analysis: CategoryBreakdownItem[];
  home_ownership_analysis: CategoryBreakdownItem[];
  income_vs_loan_scatter: ScatterPoint[];
  available_loan_intents: string[];
  available_home_ownerships: string[];
  active_model: ActiveModelSummary | null;
  recent_predictions: RecentPredictionItem[];
  recent_total: number;
  recent_page: number;
  recent_page_size: number;
}

export interface HistogramBin {
  label: string;
  count: number;
}

export interface CategoryBreakdownItem {
  category: string;
  count: number;
  avg_probability: number;
}

export interface CorrelationEntry {
  feature: string;
  correlations: Record<string, number>;
}

export interface PortfolioAnalytics {
  total_records: number;
  risk_distribution: RiskBucket[];
  default_distribution: CategoryBreakdownItem[];
  income_distribution: HistogramBin[];
  loan_amount_distribution: HistogramBin[];
  interest_rate_distribution: HistogramBin[];
  home_ownership_analysis: CategoryBreakdownItem[];
  loan_intent_analysis: CategoryBreakdownItem[];
  loan_grade_analysis: CategoryBreakdownItem[];
  correlation_matrix: CorrelationEntry[];
  monthly_trends: MonthlyTrendPoint[];
}
