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
