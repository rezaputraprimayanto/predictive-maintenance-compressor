"""
Anomaly event management service.
"""

import logging
from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.models import (
    AnomalyEvent, AnomalyEventPrediction, ModelPrediction,
    SensorContribution, Equipment, SensorReading
)
from app.services.diagnosis_service import diagnose_event
from app.services.inference_service import inference_engine, FEATURE_COLUMNS

logger = logging.getLogger(__name__)


def create_anomaly_event(
    prediction_ids: List[int],
    db: Session
) -> Optional[AnomalyEvent]:
    """Create a new anomaly event from consecutive anomaly predictions."""
    if not prediction_ids:
        return None

    predictions = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.id.in_(prediction_ids))
        .order_by(ModelPrediction.prediction_time)
        .all()
    )

    if not predictions:
        return None

    equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
    if not equipment:
        return None

    # Calculate event metrics
    start_time = predictions[0].window_start_time or predictions[0].prediction_time
    end_time = predictions[-1].window_end_time or predictions[-1].prediction_time
    ratios = [p.anomaly_ratio for p in predictions]
    errors = [p.reconstruction_error for p in predictions]

    max_ratio = max(ratios)
    mean_ratio = sum(ratios) / len(ratios)
    max_error = max(errors)

    peak_idx = ratios.index(max_ratio)
    peak_time = predictions[peak_idx].prediction_time

    # Severity
    severity = _calculate_severity(max_ratio)

    # Generate event code
    event_code = f"ANM-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"

    event = AnomalyEvent(
        equipment_id=equipment.id,
        event_code=event_code,
        start_time=start_time,
        end_time=end_time,
        peak_time=peak_time,
        max_anomaly_ratio=max_ratio,
        mean_anomaly_ratio=mean_ratio,
        max_reconstruction_error=max_error,
        severity=severity,
        status="active",
        is_email_sent=False,
        is_pdf_generated=False,
    )
    db.add(event)
    db.flush()

    # Link predictions to event
    for pred in predictions:
        link = AnomalyEventPrediction(
            anomaly_event_id=event.id,
            prediction_id=pred.id,
        )
        db.add(link)

    # Calculate and store feature contributions
    contributions = inference_engine.calculate_feature_contributions(db)
    top_variables = []
    for rank, (sensor_name, score) in enumerate(contributions, start=1):
        contrib = SensorContribution(
            anomaly_event_id=event.id,
            sensor_name=sensor_name,
            contribution_score=score,
            contribution_rank=rank,
        )
        db.add(contrib)
        top_variables.append(sensor_name)

    db.commit()

    # Run diagnosis
    diagnose_event(event.id, top_variables, db)

    db.refresh(event)
    logger.info(f"Anomaly event created: {event_code}, severity={severity}, max_ratio={max_ratio:.2f}%")

    return event


def get_top_variable(event_id: int, db: Session) -> Optional[str]:
    """Get the top contributing variable for an anomaly event."""
    contrib = (
        db.query(SensorContribution)
        .filter_by(anomaly_event_id=event_id, contribution_rank=1)
        .first()
    )
    return contrib.sensor_name if contrib else None


def acknowledge_event(event_id: int, db: Session) -> bool:
    """Acknowledge an anomaly event."""
    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        return False
    event.status = "acknowledged"
    event.updated_at = datetime.utcnow()
    db.commit()
    return True


def resolve_event(event_id: int, db: Session) -> bool:
    """Resolve an anomaly event."""
    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        return False
    event.status = "resolved"
    event.updated_at = datetime.utcnow()
    db.commit()
    return True


def _calculate_severity(anomaly_ratio: float) -> str:
    if anomaly_ratio < 80:
        return "normal"
    elif anomaly_ratio < 100:
        return "warning"
    elif anomaly_ratio <= 130:
        return "anomaly"
    else:
        return "critical"
