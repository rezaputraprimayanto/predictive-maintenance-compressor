"""
Sensor data API endpoints.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.database import get_db
from app.models.models import SensorReading, ModelPrediction
from app.schemas.schemas import (
    SensorReadingOut, SensorHistoryResponse,
    SensorGraphsResponse, SensorGraphData, SensorGraphPoint,
    AnomalyTrendPoint,
)

router = APIRouter(prefix="/api/sensors", tags=["Sensors"])

SENSOR_NAMES = [
    "TP2", "TP3", "H1", "DV_pressure",
    "Reservoirs", "Oil_temperature", "Motor_current",
]


@router.get("/latest", response_model=SensorReadingOut)
def get_latest_sensor(db: Session = Depends(get_db)):
    """Get the most recent sensor reading."""
    reading = (
        db.query(SensorReading)
        .order_by(desc(SensorReading.timestamp))
        .first()
    )
    if not reading:
        return SensorReadingOut(
            id=0, equipment_id=0, timestamp="",
            TP2=None, TP3=None, H1=None, DV_pressure=None,
            Reservoirs=None, Oil_temperature=None, Motor_current=None,
        )

    return SensorReadingOut(
        id=reading.id,
        equipment_id=reading.equipment_id,
        timestamp=reading.timestamp.isoformat(),
        TP2=reading.TP2,
        TP3=reading.TP3,
        H1=reading.H1,
        DV_pressure=reading.DV_pressure,
        Reservoirs=reading.Reservoirs,
        Oil_temperature=reading.Oil_temperature,
        Motor_current=reading.Motor_current,
    )


@router.get("/history", response_model=SensorHistoryResponse)
def get_sensor_history(
    hours: int = Query(1, ge=1, le=168),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=10, le=1000),
    db: Session = Depends(get_db),
):
    """Get sensor reading history with time range filter."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    total = (
        db.query(SensorReading)
        .filter(SensorReading.timestamp >= cutoff)
        .count()
    )

    readings = (
        db.query(SensorReading)
        .filter(SensorReading.timestamp >= cutoff)
        .order_by(desc(SensorReading.timestamp))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    data = [
        SensorReadingOut(
            id=r.id,
            equipment_id=r.equipment_id,
            timestamp=r.timestamp.isoformat(),
            TP2=r.TP2, TP3=r.TP3, H1=r.H1,
            DV_pressure=r.DV_pressure,
            Reservoirs=r.Reservoirs,
            Oil_temperature=r.Oil_temperature,
            Motor_current=r.Motor_current,
        )
        for r in readings
    ]

    return SensorHistoryResponse(data=data, total=total, page=page, page_size=page_size)


@router.get("/graphs", response_model=SensorGraphsResponse)
def get_sensor_graphs(
    hours: int = Query(1, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get time-series graph data for all sensors and anomaly ratio."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    readings = (
        db.query(SensorReading)
        .filter(SensorReading.timestamp >= cutoff)
        .order_by(SensorReading.timestamp)
        .all()
    )

    max_points = 200
    if len(readings) > max_points:
        step = len(readings) // max_points
        sampled_readings = readings[::step]
    else:
        sampled_readings = readings

    # Build per-sensor graph data
    sensors = []
    for sensor_name in SENSOR_NAMES:
        points = [
            SensorGraphPoint(
                timestamp=r.timestamp.isoformat(),
                value=getattr(r, sensor_name, None),
            )
            for r in sampled_readings
        ]
        sensors.append(SensorGraphData(sensor_name=sensor_name, data=points))

    # Get anomaly ratio data
    predictions = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.prediction_time >= cutoff)
        .order_by(ModelPrediction.prediction_time)
        .all()
    )

    if len(predictions) > max_points:
        step = len(predictions) // max_points
        sampled_predictions = predictions[::step]
    else:
        sampled_predictions = predictions

    anomaly_data = [
        AnomalyTrendPoint(
            timestamp=p.prediction_time.isoformat(),
            anomaly_ratio=round(p.anomaly_ratio, 2),
            is_anomaly=p.is_anomaly,
            threshold=100.0,
        )
        for p in sampled_predictions
    ]

    return SensorGraphsResponse(sensors=sensors, anomaly_ratio=anomaly_data)
