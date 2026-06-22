// TypeScript interfaces matching backend Pydantic schemas

export interface Equipment {
  id: number;
  equipment_code: string;
  equipment_name: string;
  equipment_type: string;
  location: string | null;
  status: string;
}

export interface DashboardSummary {
  system_status: string;
  current_anomaly_ratio: number;
  process_points: number;
  detected_anomalies_today: number;
  emails_sent_today: number;
  pdf_reports_generated: number;
  last_alert_time: string | null;
  current_time: string;
}

export interface SystemStatus {
  equipment: Equipment | null;
  model_status: string;
  email_enabled: boolean;
  simulation_running: boolean;
  last_detection_time: string | null;
  current_anomaly_ratio: number;
  system_status: string;
}

export interface AnomalyTrendPoint {
  timestamp: string;
  anomaly_ratio: number;
  is_anomaly: boolean;
  threshold: number;
}

export interface AnomalyTrendResponse {
  data: AnomalyTrendPoint[];
  current_ratio: number;
  highest_ratio: number;
  threshold: number;
}

export interface SensorSummary {
  TP2: number | null;
  TP3: number | null;
  H1: number | null;
  DV_pressure: number | null;
  Reservoirs: number | null;
  Oil_temperature: number | null;
  Motor_current: number | null;
  timestamp: string | null;
}

export interface SensorReading {
  id: number;
  equipment_id: number;
  timestamp: string;
  TP2: number | null;
  TP3: number | null;
  H1: number | null;
  DV_pressure: number | null;
  Reservoirs: number | null;
  Oil_temperature: number | null;
  Motor_current: number | null;
}

export interface SensorGraphPoint {
  timestamp: string;
  value: number | null;
}

export interface SensorGraphData {
  sensor_name: string;
  data: SensorGraphPoint[];
}

export interface SensorGraphsResponse {
  sensors: SensorGraphData[];
  anomaly_ratio: AnomalyTrendPoint[];
}

export interface Prediction {
  id: number;
  equipment_id: number;
  prediction_time: string;
  window_start_time: string | null;
  window_end_time: string | null;
  reconstruction_error: number;
  threshold_value: number;
  anomaly_ratio: number;
  is_anomaly: boolean;
  consecutive_count: number;
  severity: string | null;
  model_name: string | null;
  model_version: string | null;
}

export interface SensorContribution {
  sensor_name: string;
  contribution_score: number;
  contribution_rank: number;
}

export interface Diagnosis {
  id: number;
  rule_id: number | null;
  probable_root_cause: string;
  recommended_action: string;
  confidence_level: number | null;
}

export interface AnomalyEvent {
  id: number;
  equipment_id: number;
  event_code: string;
  start_time: string;
  end_time: string | null;
  peak_time: string | null;
  max_anomaly_ratio: number | null;
  mean_anomaly_ratio: number | null;
  max_reconstruction_error: number | null;
  severity: string | null;
  status: string;
  is_email_sent: boolean;
  is_pdf_generated: boolean;
  top_variable: string | null;
  created_at: string | null;
}

export interface AnomalyEventDetail extends AnomalyEvent {
  equipment: Equipment | null;
  contributions: SensorContribution[];
  diagnoses: Diagnosis[];
  sensor_snapshot: SensorSummary | null;
  email_logs: EmailLog[];
  pdf_reports: Report[];
}

export interface AnomalyListResponse {
  data: AnomalyEvent[];
  total: number;
  page: number;
  page_size: number;
}

export interface Report {
  id: number;
  anomaly_event_id: number;
  report_code: string;
  file_path: string;
  generated_at: string | null;
  is_email_attached: boolean;
}

export interface ReportListResponse {
  data: Report[];
  total: number;
}

export interface EmailLog {
  id: number;
  anomaly_event_id: number;
  recipient_email: string;
  subject: string | null;
  status: string;
  sent_at: string | null;
  error_message: string | null;
  created_at: string | null;
}

export interface SettingItem {
  setting_key: string;
  setting_value: string;
  setting_type: string;
  description: string | null;
}

export interface Division {
  id: number;
  division_name: string;
  description: string | null;
  is_active: boolean;
}

export interface EmailRecipient {
  id: number;
  division_id: number | null;
  recipient_name: string;
  recipient_email: string;
  is_active: boolean;
}

export interface SettingsResponse {
  settings: SettingItem[];
  divisions: Division[];
  email_recipients: EmailRecipient[];
}

export interface SimulationStatus {
  is_running: boolean;
  current_row_index: number;
  simulation_time: string | null;
  speed_multiplier: number;
  source_file: string | null;
  total_rows: number | null;
  progress_percent: number | null;
}

export interface SimulationControlResponse {
  success: boolean;
  message: string;
  status: SimulationStatus | null;
}

export interface MessageResponse {
  success: boolean;
  message: string;
}

export type SeverityLevel = "normal" | "warning" | "anomaly" | "critical";
