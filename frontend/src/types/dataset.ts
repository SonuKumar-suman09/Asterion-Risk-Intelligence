export interface DatasetColumn {
  id: string;
  column_name: string;
  inferred_dtype: string;
  missing_count: number;
  unique_count: number;
  summary_stats: Record<string, unknown>;
}

export interface QualityReport {
  total_rows: number;
  total_columns: number;
  total_missing_cells: number;
  missing_pct: number;
  missing_by_column: Record<string, number>;
  duplicate_count: number;
  invalid_count: number;
  invalid_rules: Record<string, number>;
  has_target_label: boolean;
}

export interface DatasetSummary {
  id: string;
  uploaded_by: string;
  name: string;
  filename: string;
  row_count: number;
  column_count: number;
  missing_pct: number;
  duplicate_count: number;
  invalid_count: number;
  quality_report: QualityReport;
  schema_version: string;
  profile_id?: string;
  source_name?: string | null;
  target_column?: string | null;
  column_mapping?: Record<string, string>;
  profiling_report?: Record<string, unknown>;
  created_at: string;
}

export interface DatasetDetail extends DatasetSummary {
  columns: DatasetColumn[];
  preview_rows: Array<Record<string, string | number | null>>;
  total_preview_rows: number;
}

export interface SchemaFieldSpec {
  name: string;
  dtype: string;
  required: boolean;
  description: string;
  constraints: string;
}

export interface DatasetProfile {
  profile_id: string;
  display_name: string;
  source_name: string;
  source_url: string;
  license_info: string;
  version: string;
  numeric_features: string[];
  categorical_features: string[];
  optional_features: string[];
  identifier_columns: string[];
  leakage_columns: string[];
  target_column: string | null;
  positive_labels: string[];
  negative_labels: string[];
  excluded_target_labels: string[];
  known_limitations: string;
}

export interface DatasetInspectColumn {
  incoming_column: string;
  inferred_dtype: string;
  missing_count: number;
  unique_count: number;
  suggested_field: string | null;
  confidence: string;
  is_potential_leakage: boolean;
}

export interface DatasetInspectResponse {
  row_count: number;
  column_count: number;
  duplicate_count: number;
  detected_profile_id: string;
  detected_profile_name: string;
  match_ratio: number;
  suggested_target_column: string | null;
  suggested_mapping: Record<string, string>;
  columns: DatasetInspectColumn[];
  leakage_warnings: string[];
  preview_rows: Array<Record<string, string | number | null>>;
}
