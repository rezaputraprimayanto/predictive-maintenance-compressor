"""
Anomaly events API endpoints.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.database import get_db
from app.models.models import (
    AnomalyEvent, SensorContribution, AnomalyDiagnosis,
    EmailNotificationLog, PdfReport, SensorReading, Equipment,
)
from app.schemas.schemas import (
    AnomalyEventOut, AnomalyEventDetail, AnomalyListResponse,
    SensorContributionOut, DiagnosisOut, SensorSummary,
    EmailLogOut, ReportOut, EquipmentOut, MessageResponse,
)
from app.services.anomaly_service import acknowledge_event, resolve_event

router = APIRouter(prefix="/api/anomalies", tags=["Anomalies"])


@router.get("", response_model=AnomalyListResponse)
def list_anomalies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=5, le=100),
    severity: str = Query(None),
    status: str = Query(None),
    db: Session = Depends(get_db),
):
    """List anomaly events with pagination and filters."""
    query = db.query(AnomalyEvent)

    if severity:
        query = query.filter(AnomalyEvent.severity == severity)
    if status:
        query = query.filter(AnomalyEvent.status == status)

    total = query.count()

    events = (
        query.order_by(desc(AnomalyEvent.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    data = []
    for e in events:
        # Get top variable
        top_contrib = (
            db.query(SensorContribution)
            .filter_by(anomaly_event_id=e.id, contribution_rank=1)
            .first()
        )
        top_var = top_contrib.sensor_name if top_contrib else None

        data.append(AnomalyEventOut(
            id=e.id,
            equipment_id=e.equipment_id,
            event_code=e.event_code,
            start_time=e.start_time.isoformat() if e.start_time else "",
            end_time=e.end_time.isoformat() if e.end_time else None,
            peak_time=e.peak_time.isoformat() if e.peak_time else None,
            max_anomaly_ratio=round(e.max_anomaly_ratio, 2) if e.max_anomaly_ratio else None,
            mean_anomaly_ratio=round(e.mean_anomaly_ratio, 2) if e.mean_anomaly_ratio else None,
            max_reconstruction_error=round(e.max_reconstruction_error, 2) if e.max_reconstruction_error else None,
            severity=e.severity,
            status=e.status,
            is_email_sent=e.is_email_sent,
            is_pdf_generated=e.is_pdf_generated,
            top_variable=top_var,
            created_at=e.created_at.isoformat() if e.created_at else None,
        ))

    return AnomalyListResponse(data=data, total=total, page=page, page_size=page_size)


@router.get("/{event_id}", response_model=AnomalyEventDetail)
def get_anomaly_detail(event_id: int, db: Session = Depends(get_db)):
    """Get full anomaly event detail."""
    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Anomaly event not found")

    equipment = db.query(Equipment).filter_by(id=event.equipment_id).first()

    # Contributions
    contributions = (
        db.query(SensorContribution)
        .filter_by(anomaly_event_id=event.id)
        .order_by(SensorContribution.contribution_rank)
        .all()
    )
    contrib_out = [
        SensorContributionOut(
            sensor_name=c.sensor_name,
            contribution_score=round(c.contribution_score, 4),
            contribution_rank=c.contribution_rank,
        )
        for c in contributions
    ]

    # Diagnoses
    diagnoses = db.query(AnomalyDiagnosis).filter_by(anomaly_event_id=event.id).all()
    diag_out = [
        DiagnosisOut(
            id=d.id,
            rule_id=d.rule_id,
            probable_root_cause=d.probable_root_cause,
            recommended_action=d.recommended_action,
            confidence_level=d.confidence_level,
        )
        for d in diagnoses
    ]

    # Sensor snapshot
    sensor_snapshot = None
    snapshot_time = event.peak_time or event.end_time or event.start_time
    if snapshot_time:
        reading = (
            db.query(SensorReading)
            .filter(
                SensorReading.equipment_id == event.equipment_id,
                SensorReading.timestamp <= snapshot_time,
            )
            .order_by(desc(SensorReading.timestamp))
            .first()
        )
        if reading:
            sensor_snapshot = SensorSummary(
                TP2=reading.TP2,
                TP3=reading.TP3,
                H1=reading.H1,
                DV_pressure=reading.DV_pressure,
                Reservoirs=reading.Reservoirs,
                Oil_temperature=reading.Oil_temperature,
                Motor_current=reading.Motor_current,
                timestamp=reading.timestamp.isoformat(),
            )

    # Email logs
    email_logs = db.query(EmailNotificationLog).filter_by(anomaly_event_id=event.id).all()
    email_out = [
        EmailLogOut(
            id=l.id,
            anomaly_event_id=l.anomaly_event_id,
            recipient_email=l.recipient_email,
            subject=l.subject,
            status=l.status,
            sent_at=l.sent_at.isoformat() if l.sent_at else None,
            error_message=l.error_message,
            created_at=l.created_at.isoformat() if l.created_at else None,
        )
        for l in email_logs
    ]

    # PDF reports
    pdf_reports = db.query(PdfReport).filter_by(anomaly_event_id=event.id).all()
    report_out = [
        ReportOut(
            id=r.id,
            anomaly_event_id=r.anomaly_event_id,
            report_code=r.report_code,
            file_path=r.file_path,
            generated_at=r.generated_at.isoformat() if r.generated_at else None,
            is_email_attached=r.is_email_attached,
        )
        for r in pdf_reports
    ]

    top_contrib = contrib_out[0].sensor_name if contrib_out else None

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

    return AnomalyEventDetail(
        id=event.id,
        equipment_id=event.equipment_id,
        event_code=event.event_code,
        start_time=event.start_time.isoformat() if event.start_time else "",
        end_time=event.end_time.isoformat() if event.end_time else None,
        peak_time=event.peak_time.isoformat() if event.peak_time else None,
        max_anomaly_ratio=round(event.max_anomaly_ratio, 2) if event.max_anomaly_ratio else None,
        mean_anomaly_ratio=round(event.mean_anomaly_ratio, 2) if event.mean_anomaly_ratio else None,
        max_reconstruction_error=round(event.max_reconstruction_error, 2) if event.max_reconstruction_error else None,
        severity=event.severity,
        status=event.status,
        is_email_sent=event.is_email_sent,
        is_pdf_generated=event.is_pdf_generated,
        top_variable=top_contrib,
        created_at=event.created_at.isoformat() if event.created_at else None,
        equipment=equip_out,
        contributions=contrib_out,
        diagnoses=diag_out,
        sensor_snapshot=sensor_snapshot,
        email_logs=email_out,
        pdf_reports=report_out,
    )


@router.post("/{event_id}/acknowledge", response_model=MessageResponse)
def acknowledge_anomaly(event_id: int, db: Session = Depends(get_db)):
    """Acknowledge an anomaly event."""
    if acknowledge_event(event_id, db):
        return MessageResponse(success=True, message="Event acknowledged.")
    raise HTTPException(status_code=404, detail="Event not found")


@router.post("/{event_id}/resolve", response_model=MessageResponse)
def resolve_anomaly(event_id: int, db: Session = Depends(get_db)):
    """Resolve an anomaly event."""
    if resolve_event(event_id, db):
        return MessageResponse(success=True, message="Event resolved.")
    raise HTTPException(status_code=404, detail="Event not found")
