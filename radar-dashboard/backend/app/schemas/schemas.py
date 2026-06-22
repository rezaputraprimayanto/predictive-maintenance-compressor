"""
Pydantic v2 schemas for all API request and response types.
"""

from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, ConfigDict


# ---------- Equipment ----------

class EquipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_code: str
    equipment_name: str
    equipment_type: str
    location: Optional[str] = None
    status: str


# ---------- Dashboard ----------

class DashboardSummary(BaseModel):
    system_status: str
    current_anomaly_ratio: float
    process_points: int
    detected_anomalies_today: int
    emails_sent_today: int
    pdf_reports_generated: int
    last_alert_time: Optional[str] = None
    current_time: str


class SystemStatus(BaseModel):
    equipment: Optional[EquipmentOut] = None
    model_status: str
    email_enabled: bool
    simulation_running: bool
    last_detection_time: Optional[str] = None
    current_anomaly_ratio: float
    system_status: str


class AnomalyTrendPoint(BaseModel):
    timestamp: str
    anomaly_ratio: float
    is_anomaly: bool
    threshold: float


class AnomalyTrendResponse(BaseModel):
    data: List[AnomalyTrendPoint]
    current_ratio: float
    highest_ratio: float
    threshold: float


class SensorSummary(BaseModel):
    TP2: Optional[float] = None
    TP3: Optional[float] = None
    H1: Optional[float] = None
    DV_pressure: Optional[float] = None
    Reservoirs: Optional[float] = None
    Oil_temperature: Optional[float] = None
    Motor_current: Optional[float] = None
    timestamp: Optional[str] = None


# ---------- Sensors ----------

class SensorReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    timestamp: str
    TP2: Optional[float] = None
    TP3: Optional[float] = None
    H1: Optional[float] = None
    DV_pressure: Optional[float] = None
    Reservoirs: Optional[float] = None
    Oil_temperature: Optional[float] = None
    Motor_current: Optional[float] = None


class SensorHistoryResponse(BaseModel):
    data: List[SensorReadingOut]
    total: int
    page: int
    page_size: int


class SensorGraphPoint(BaseModel):
    timestamp: str
    value: Optional[float] = None


class SensorGraphData(BaseModel):
    sensor_name: str
    data: List[SensorGraphPoint]


class SensorGraphsResponse(BaseModel):
    sensors: List[SensorGraphData]
    anomaly_ratio: List[AnomalyTrendPoint]


# ---------- Predictions ----------

class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    prediction_time: str
    window_start_time: Optional[str] = None
    window_end_time: Optional[str] = None
    reconstruction_error: float
    threshold_value: float
    anomaly_ratio: float
    is_anomaly: bool
    consecutive_count: int
    severity: Optional[str] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None


class PredictionHistoryResponse(BaseModel):
    data: List[PredictionOut]
    total: int
    page: int
    page_size: int


class PredictionRunResponse(BaseModel):
    success: bool
    message: str
    prediction: Optional[PredictionOut] = None


# ---------- Anomaly Events ----------

class SensorContributionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sensor_name: str
    contribution_score: float
    contribution_rank: int


class DiagnosisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rule_id: Optional[int] = None
    probable_root_cause: str
    recommended_action: str
    confidence_level: Optional[float] = None


class AnomalyEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    event_code: str
    start_time: str
    end_time: Optional[str] = None
    peak_time: Optional[str] = None
    max_anomaly_ratio: Optional[float] = None
    mean_anomaly_ratio: Optional[float] = None
    max_reconstruction_error: Optional[float] = None
    severity: Optional[str] = None
    status: str
    is_email_sent: bool
    is_pdf_generated: bool
    top_variable: Optional[str] = None
    created_at: Optional[str] = None


class AnomalyEventDetail(AnomalyEventOut):
    equipment: Optional[EquipmentOut] = None
    contributions: List[SensorContributionOut] = []
    diagnoses: List[DiagnosisOut] = []
    sensor_snapshot: Optional[SensorSummary] = None
    email_logs: List["EmailLogOut"] = []
    pdf_reports: List["ReportOut"] = []


class AnomalyListResponse(BaseModel):
    data: List[AnomalyEventOut]
    total: int
    page: int
    page_size: int


# ---------- Reports ----------

class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    anomaly_event_id: int
    report_code: str
    file_path: str
    generated_at: Optional[str] = None
    is_email_attached: bool


class ReportListResponse(BaseModel):
    data: List[ReportOut]
    total: int


# ---------- Email ----------

class EmailLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    anomaly_event_id: int
    recipient_email: str
    subject: Optional[str] = None
    status: str
    sent_at: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None


class EmailLogListResponse(BaseModel):
    data: List[EmailLogOut]
    total: int


class EmailTestRequest(BaseModel):
    recipient_email: str


class EmailActionResponse(BaseModel):
    success: bool
    message: str


# ---------- Settings ----------

class SettingItem(BaseModel):
    setting_key: str
    setting_value: str
    setting_type: str
    description: Optional[str] = None


class DivisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    division_name: str
    description: Optional[str] = None
    is_active: bool


class EmailRecipientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    division_id: Optional[int] = None
    recipient_name: str
    recipient_email: str
    is_active: bool


class SettingsResponse(BaseModel):
    settings: List[SettingItem]
    divisions: List[DivisionOut]
    email_recipients: List[EmailRecipientOut]


class SettingsUpdate(BaseModel):
    settings: Optional[List[SettingItem]] = None
    email_recipients: Optional[List[dict]] = None


# ---------- Simulation ----------

class SimulationStatusOut(BaseModel):
    is_running: bool
    current_row_index: int
    simulation_time: Optional[str] = None
    speed_multiplier: float
    source_file: Optional[str] = None
    total_rows: Optional[int] = None
    progress_percent: Optional[float] = None


class SimulationControlResponse(BaseModel):
    success: bool
    message: str
    status: Optional[SimulationStatusOut] = None


# ---------- Generic ----------

class MessageResponse(BaseModel):
    success: bool
    message: str
