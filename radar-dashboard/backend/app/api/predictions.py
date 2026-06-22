"""
Predictions API endpoints.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.database import get_db
from app.models.models import ModelPrediction
from app.schemas.schemas import (
    PredictionOut, PredictionHistoryResponse, PredictionRunResponse,
)
from app.services.inference_service import inference_engine

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.post("/run", response_model=PredictionRunResponse)
def run_prediction(db: Session = Depends(get_db)):
    """Manually trigger an inference run."""
    if not inference_engine.is_loaded:
        return PredictionRunResponse(
            success=False,
            message="Model not loaded. Cannot run inference.",
        )

    prediction = inference_engine.run_inference(db)
    if not prediction:
        return PredictionRunResponse(
            success=False,
            message="Inference failed. Not enough sensor data or model error.",
        )

    pred_out = _prediction_to_schema(prediction)
    return PredictionRunResponse(
        success=True,
        message=f"Inference complete. Anomaly ratio: {prediction.anomaly_ratio:.2f}%",
        prediction=pred_out,
    )


@router.get("/latest", response_model=PredictionOut)
def get_latest_prediction(db: Session = Depends(get_db)):
    """Get the most recent prediction."""
    pred = (
        db.query(ModelPrediction)
        .order_by(desc(ModelPrediction.prediction_time))
        .first()
    )
    if not pred:
        return PredictionOut(
            id=0, equipment_id=0, prediction_time="",
            reconstruction_error=0, threshold_value=0,
            anomaly_ratio=0, is_anomaly=False, consecutive_count=0,
        )
    return _prediction_to_schema(pred)


@router.get("/history", response_model=PredictionHistoryResponse)
def get_prediction_history(
    hours: int = Query(24, ge=1, le=168),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=10, le=500),
    db: Session = Depends(get_db),
):
    """Get prediction history."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    total = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.prediction_time >= cutoff)
        .count()
    )

    predictions = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.prediction_time >= cutoff)
        .order_by(desc(ModelPrediction.prediction_time))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    data = [_prediction_to_schema(p) for p in predictions]
    return PredictionHistoryResponse(data=data, total=total, page=page, page_size=page_size)


def _prediction_to_schema(pred: ModelPrediction) -> PredictionOut:
    return PredictionOut(
        id=pred.id,
        equipment_id=pred.equipment_id,
        prediction_time=pred.prediction_time.isoformat() if pred.prediction_time else "",
        window_start_time=pred.window_start_time.isoformat() if pred.window_start_time else None,
        window_end_time=pred.window_end_time.isoformat() if pred.window_end_time else None,
        reconstruction_error=round(pred.reconstruction_error, 4),
        threshold_value=round(pred.threshold_value, 4),
        anomaly_ratio=round(pred.anomaly_ratio, 2),
        is_anomaly=pred.is_anomaly,
        consecutive_count=pred.consecutive_count,
        severity=pred.severity,
        model_name=pred.model_name,
        model_version=pred.model_version,
    )
