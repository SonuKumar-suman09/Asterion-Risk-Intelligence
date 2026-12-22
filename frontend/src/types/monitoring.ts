export interface ModelMetric {
  id: string;
  split: string;
  accuracy: number;
  precision_score: number;
  recall_score: number;
  f1_score: number;
  roc_auc: number;
  pr_auc: number;
  log_loss: number;
  brier_score: number | null;
}

export interface CalibrationMethodStats {
  brier_score: number;
  log_loss: number;
  ece?: number;
  curve: Array<{ mean_predicted: number; fraction_positive: number }>;
}

export interface CalibrationReport {
  selected_method?: string;
  methods?: Record<string, CalibrationMethodStats>;
}

export interface ModelVersion {
  id: string;
  model_name: string;
  version: string;
  is_active: boolean;
  trained_at: string;
  calibration_report?: CalibrationReport;
  metrics: ModelMetric[];
}

export interface ScoreBin {
  bin_label: string;
  count: number;
}

export interface LivePerformanceMetrics {
  verified_count: number;
  accuracy: number;
  precision_score: number;
  recall_score: number;
  f1_score: number;
  roc_auc: number | null;
  pr_auc: number | null;
  brier_score: number;
}

export interface FairnessGroupMetric {
  attribute: string;
  group: string;
  count: number;
  low_sample_warning?: boolean;
  avg_predicted_probability: number;
  high_risk_rate: number;
  verified_default_rate: number | null;
  tpr?: number | null;
  fpr?: number | null;
  fnr?: number | null;
}

export interface MonitoringOverview {
  monitoring_timestamp: string;
  reference_row_count: number;
  registered_models: ModelVersion[];
  prediction_volume_total: number;
  prediction_distribution: ScoreBin[];
  verified_outcome_count: number;
  live_performance_status: string;
  live_performance: LivePerformanceMetrics | null;
  fairness_evaluation: FairnessGroupMetric[];
  fairness_summary?: Record<
    string,
    { demographic_parity_gap: number | null; equal_opportunity_gap: number | null }
  >;
  fairness_note: string;
}

export interface FeatureDriftItem {
  feature: string;
  feature_type: "numeric" | "categorical";
  psi: number;
  status: "stable" | "moderate_shift" | "significant_drift";
  reference_summary: string;
  current_summary: string;
}

export interface DriftResponse {
  monitoring_timestamp: string;
  reference_dataset_version?: string;
  reference_row_count: number;
  current_sample_count: number;
  sample_size_warning?: string | null;
  overall_psi: number | null;
  overall_status: string;
  prediction_drift_psi?: number | null;
  prediction_drift_status?: string;
  features: FeatureDriftItem[];
}

export interface MonitoringSnapshot {
  id: string;
  reference_dataset_version: string;
  reference_row_count: number;
  current_sample_count: number;
  overall_psi: number | null;
  overall_status: string;
  verified_outcome_count: number;
  verified_roc_auc: number | null;
  recorded_at: string;
}

export interface ThresholdEvaluationPoint {
  threshold: number;
  precision: number;
  recall: number;
  f1_score: number;
  false_positives: number;
  false_negatives: number;
  expected_total_cost_inr: number;
  expected_cost_per_app_inr: number;
}

export interface CostOptimizationResponse {
  available: boolean;
  message: string;
  verified_sample_count: number;
  cost_fp_inr: number;
  cost_fn_inr: number;
  optimal_threshold: number | null;
  min_expected_total_cost_inr: number | null;
  thresholds: ThresholdEvaluationPoint[];
  disclaimer: string;
}
