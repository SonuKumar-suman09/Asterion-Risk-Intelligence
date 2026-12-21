export type AlertSeverity = "low" | "medium" | "high" | "critical";
export type AlertStatus = "open" | "reviewed" | "dismissed";

export interface AlertRecord {
  id: string;
  prediction_id: string | null;
  reviewed_by: string | null;
  anomaly_score: number;
  severity: AlertSeverity;
  rule_triggered: string;
  feature_snapshot: Record<string, number | null>;
  status: AlertStatus;
  review_notes: string | null;
  created_at: string;
  reviewed_at: string | null;
  disclaimer: string;
}

export interface AnomalyScanResponse {
  scanned_count: number;
  anomalies_detected: number;
  alerts: AlertRecord[];
}
