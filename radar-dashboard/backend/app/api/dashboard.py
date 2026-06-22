"""
Dashboard API endpoints.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.db.database import get_db
from app.models.models import (
    Equipment, ModelPrediction, AnomalyEvent,
    EmailNotificationLog, PdfReport, SystemSetting, SensorReading,
)
from app.schemas.schemas import (
    DashboardSummary, SystemStatus, AnomalyTrendResponse,
    AnomalyTrendPoint, SensorSummary, EquipmentOut,
)
from app.services.inference_service import inference_engine

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Get dashboard overview summary."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Latest prediction for current anomaly ratio
    latest_pred = (
        db.query(ModelPrediction)
        .order_by(desc(ModelPrediction.prediction_time))
        .first()
    )
    current_ratio = latest_pred.anomaly_ratio if latest_pred else 0.0

    # System status based on ratio
    system_status = _get_system_status(current_ratio)

    # Counts
    process_points = db.query(func.count(SensorReading.id)).scalar() or 0

    anomalies_today = (
        db.query(func.count(AnomalyEvent.id))
        .filter(AnomalyEvent.created_at >= today_start)
        .scalar() or 0
    )

    emails_today = (
        db.query(func.count(EmailNotificationLog.id))
        .filter(
            EmailNotificationLog.status == "sent",
            EmailNotificationLog.sent_at >= today_start,
        )
        .scalar() or 0
    )

    pdf_count = db.query(func.count(PdfReport.id)).scalar() or 0

    # Last alert time
    last_event = (
        db.query(AnomalyEvent)
        .order_by(desc(AnomalyEvent.created_at))
        .first()
    )
    last_alert = last_event.created_at.isoformat() if last_event and last_event.created_at else None

    return DashboardSummary(
        system_status=system_status,
        current_anomaly_ratio=round(current_ratio, 2),
        process_points=process_points,
        detected_anomalies_today=anomalies_today,
        emails_sent_today=emails_today,
        pdf_reports_generated=pdf_count,
        last_alert_time=last_alert,
        current_time=now.isoformat(),
    )


@router.get("/current-status", response_model=SystemStatus)
def get_current_status(db: Session = Depends(get_db)):
    """Get current system status including model and email status."""
    equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()

    latest_pred = (
        db.query(ModelPrediction)
        .order_by(desc(ModelPrediction.prediction_time))
        .first()
    )
    current_ratio = latest_pred.anomaly_ratio if latest_pred else 0.0

    email_setting = (
        db.query(SystemSetting)
        .filter_by(setting_key="email_notification_enabled")
        .first()
    )
    email_enabled = email_setting and email_setting.setting_value.lower() == "true"

    from app.services.simulation_service import simulation_engine
    sim_running = simulation_engine.is_running

    last_detection = None
    if latest_pred:
        last_detection = latest_pred.prediction_time.isoformat()

    equip_out = None
    if equipment:
        equip_out = EquipmentOut(
            id=equipment.id,
            equipment_code=equipment.equipment_code,
            equipment_name=equipment.equipment_name,
            equipment_type=equipment.equipment_type,
            location=equipment.location,
            status=equipment.status,
        )

    return SystemStatus(
        equipment=equip_out,
        model_status=inference_engine.get_status(),
        email_enabled=email_enabled,
        simulation_running=sim_running,
        last_detection_time=last_detection,
        current_anomaly_ratio=round(current_ratio, 2),
        system_status=_get_system_status(current_ratio),
    )


@router.get("/anomaly-trend", response_model=AnomalyTrendResponse)
def get_anomaly_trend(
    hours: int = Query(1, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get anomaly ratio trend data."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    # Get threshold
    threshold_setting = db.query(SystemSetting).filter_by(setting_key="anomaly_threshold").first()
    threshold = float(threshold_setting.setting_value) if threshold_setting else 388.03

    predictions = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.prediction_time >= cutoff)
        .order_by(ModelPrediction.prediction_time)
        .all()
    )

    data = []
    highest = 0.0
    current = 0.0
    for p in predictions:
        ratio = p.anomaly_ratio
        if ratio > highest:
            highest = ratio
        current = ratio

    max_points = 200
    if len(predictions) > max_points:
        step = len(predictions) // max_points
        predictions = predictions[::step]

    for p in predictions:
        data.append(AnomalyTrendPoint(
            timestamp=p.prediction_time.isoformat(),
            anomaly_ratio=round(p.anomaly_ratio, 2),
            is_anomaly=p.is_anomaly,
            threshold=100.0,
        ))

    return AnomalyTrendResponse(
        data=data,
        current_ratio=round(current, 2),
        highest_ratio=round(highest, 2),
        threshold=100.0,
    )


@router.get("/sensor-summary", response_model=SensorSummary)
def get_sensor_summary(db: Session = Depends(get_db)):
    """Get latest sensor values."""
    reading = (
        db.query(SensorReading)
        .order_by(desc(SensorReading.timestamp))
        .first()
    )

    if not reading:
        return SensorSummary()

    return SensorSummary(
        TP2=reading.TP2,
        TP3=reading.TP3,
        H1=reading.H1,
        DV_pressure=reading.DV_pressure,
        Reservoirs=reading.Reservoirs,
        Oil_temperature=reading.Oil_temperature,
        Motor_current=reading.Motor_current,
        timestamp=reading.timestamp.isoformat() if reading.timestamp else None,
    )


def _get_system_status(ratio: float) -> str:
    if ratio < 80:
        return "normal"
    elif ratio < 100:
        return "warning"
    elif ratio <= 130:
        return "anomaly"
    else:
        return "critical"
