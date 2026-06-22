"""
Inference service: loads PyTorch LSTM Autoencoder and runs predictions.
"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple

import numpy as np
import torch
import torch.nn as nn
import joblib
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.config import settings
from app.models.models import (
    SensorReading, ModelPrediction, ModelRegistry, SystemSetting, Equipment
)

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "TP2", "TP3", "H1", "DV_pressure",
    "Reservoirs", "Oil_temperature", "Motor_current"
]


class LSTMAutoencoder(nn.Module):
    """LSTM Autoencoder matching the trained architecture."""

    def __init__(
        self,
        window_size: int = 60,
        n_features: int = 7,
        encoder_hidden_dim: int = 64,
        latent_dim: int = 32,
        dropout_rate: float = 0.2,
    ):
        super().__init__()
        self.window_size = window_size
        self.n_features = n_features
        self.encoder_hidden_dim = encoder_hidden_dim
        self.latent_dim = latent_dim
        self.encoder_lstm = nn.LSTM(
            input_size=n_features,
            hidden_size=encoder_hidden_dim,
            batch_first=True
        )
        self.encoder_dropout = nn.Dropout(dropout_rate)
        self.bottleneck = nn.Linear(encoder_hidden_dim, latent_dim)
        self.activation = nn.ReLU()
        self.decoder_lstm = nn.LSTM(
            input_size=latent_dim,
            hidden_size=encoder_hidden_dim,
            batch_first=True
        )
        self.decoder_dropout = nn.Dropout(dropout_rate)
        self.reconstruction = nn.Linear(encoder_hidden_dim, n_features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (hidden, _) = self.encoder_lstm(x)
        encoded = hidden[-1]
        encoded = self.encoder_dropout(encoded)
        latent = self.activation(self.bottleneck(encoded))
        repeated = latent.unsqueeze(1).repeat(1, self.window_size, 1)
        decoded, _ = self.decoder_lstm(repeated)
        decoded = self.decoder_dropout(decoded)
        output = self.reconstruction(decoded)
        return output


class InferenceEngine:
    """Manages model loading and inference execution."""

    def __init__(self):
        self.model: Optional[LSTMAutoencoder] = None
        self.scaler = None
        self.device = torch.device("cpu")
        self.is_loaded = False
        self.consecutive_anomaly_count = 0
        self._anomaly_predictions_buffer: List[int] = []

    def load_model(self):
        """Load the PyTorch model and scaler from disk."""
        model_path = settings.get_model_path()
        scaler_path = settings.get_scaler_path()

        if not model_path.exists():
            logger.warning(f"Model file not found at {model_path}. Inference disabled.")
            return

        if not scaler_path.exists():
            logger.warning(f"Scaler file not found at {scaler_path}. Inference disabled.")
            return

        try:
            # Load model
            self.model = LSTMAutoencoder(
                window_size=60,
                n_features=7,
                encoder_hidden_dim=64,
                latent_dim=32,
                dropout_rate=0.2,
            )
            checkpoint = torch.load(model_path, map_location=self.device, weights_only=True)
            if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                state_dict = checkpoint["model_state_dict"]
            else:
                state_dict = checkpoint
            self.model.load_state_dict(state_dict)
            self.model.eval()
            self.model.to(self.device)

            # Load scaler
            self.scaler = joblib.load(scaler_path)

            self.is_loaded = True
            logger.info("Model and scaler loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.is_loaded = False

    def get_status(self) -> str:
        """Return model status string."""
        if self.is_loaded:
            return "loaded"
        return "not_loaded"

    def run_inference(self, db: Session) -> Optional[ModelPrediction]:
        """Run inference on the latest sensor window."""
        if not self.is_loaded:
            logger.warning("Model not loaded. Skipping inference.")
            return None

        # Get equipment
        equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
        if not equipment:
            logger.warning("Equipment not found.")
            return None

        # Get threshold from settings
        threshold_setting = db.query(SystemSetting).filter_by(
            setting_key="anomaly_threshold"
        ).first()
        threshold_value = float(threshold_setting.setting_value) if threshold_setting else 388.02940949999885

        min_consec_setting = db.query(SystemSetting).filter_by(
            setting_key="min_consecutive_anomaly"
        ).first()
        min_consecutive = int(min_consec_setting.setting_value) if min_consec_setting else 4

        # Fetch latest 60 sensor readings
        readings = (
            db.query(SensorReading)
            .filter(SensorReading.equipment_id == equipment.id)
            .order_by(desc(SensorReading.timestamp))
            .limit(60)
            .all()
        )

        if len(readings) < 60:
            logger.info(f"Not enough readings ({len(readings)}/60). Skipping inference.")
            return None

        # Reverse to chronological order
        readings = list(reversed(readings))

        # Extract features
        features = np.array([
            [
                r.TP2 or 0.0, r.TP3 or 0.0, r.H1 or 0.0,
                r.DV_pressure or 0.0, r.Reservoirs or 0.0,
                r.Oil_temperature or 0.0, r.Motor_current or 0.0,
            ]
            for r in readings
        ], dtype=np.float64)

        # Scale features
        features_scaled = self.scaler.transform(features)

        # Create tensor: shape [1, 60, 7]
        input_tensor = torch.FloatTensor(features_scaled).unsqueeze(0).to(self.device)

        # Forward pass
        with torch.no_grad():
            reconstructed = self.model(input_tensor)

        # Calculate reconstruction error (mean absolute error summed across features)
        mae = torch.abs(input_tensor - reconstructed)
        reconstruction_error = float(mae.sum(dim=(1, 2)).item())

        # Anomaly ratio
        anomaly_ratio = (reconstruction_error / threshold_value) * 100.0
        is_anomaly = anomaly_ratio >= 100.0

        # Track consecutive anomalies
        if is_anomaly:
            self.consecutive_anomaly_count += 1
        else:
            self.consecutive_anomaly_count = 0

        # Determine severity
        severity = self._calculate_severity(anomaly_ratio)

        # Get model registry
        model_reg = db.query(ModelRegistry).filter_by(is_active=True).first()

        # Create prediction
        now = datetime.utcnow()
        prediction = ModelPrediction(
            equipment_id=equipment.id,
            prediction_time=now,
            window_start_time=readings[0].timestamp,
            window_end_time=readings[-1].timestamp,
            reconstruction_error=reconstruction_error,
            threshold_value=threshold_value,
            anomaly_ratio=anomaly_ratio,
            is_anomaly=is_anomaly,
            consecutive_count=self.consecutive_anomaly_count,
            severity=severity,
            model_name=model_reg.model_name if model_reg else "LSTM Autoencoder",
            model_version=model_reg.model_version if model_reg else "pytorch-v1",
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        logger.info(
            f"Inference complete: error={reconstruction_error:.2f}, "
            f"ratio={anomaly_ratio:.2f}%, anomaly={is_anomaly}, "
            f"consecutive={self.consecutive_anomaly_count}"
        )

        # Track for anomaly event creation
        if is_anomaly:
            self._anomaly_predictions_buffer.append(prediction.id)
        else:
            self._anomaly_predictions_buffer.clear()

        # Calculate per-feature contributions for the current prediction
        per_feature_errors = float(mae.mean(dim=1).sum().item())
        feature_contributions = []
        for i, col in enumerate(FEATURE_COLUMNS):
            contrib = float(mae[0, :, i].sum().item())
            feature_contributions.append((col, contrib))
        feature_contributions.sort(key=lambda x: x[1], reverse=True)

        return prediction

    def get_consecutive_count(self) -> int:
        return self.consecutive_anomaly_count

    def get_anomaly_buffer(self) -> List[int]:
        return list(self._anomaly_predictions_buffer)

    def clear_anomaly_buffer(self):
        self._anomaly_predictions_buffer.clear()
        self.consecutive_anomaly_count = 0

    def calculate_feature_contributions(self, db: Session) -> List[Tuple[str, float]]:
        """Calculate feature contributions from the latest inference window."""
        if not self.is_loaded:
            return []

        equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
        if not equipment:
            return []

        readings = (
            db.query(SensorReading)
            .filter(SensorReading.equipment_id == equipment.id)
            .order_by(desc(SensorReading.timestamp))
            .limit(60)
            .all()
        )

        if len(readings) < 60:
            return []

        readings = list(reversed(readings))
        features = np.array([
            [
                r.TP2 or 0.0, r.TP3 or 0.0, r.H1 or 0.0,
                r.DV_pressure or 0.0, r.Reservoirs or 0.0,
                r.Oil_temperature or 0.0, r.Motor_current or 0.0,
            ]
            for r in readings
        ], dtype=np.float64)

        features_scaled = self.scaler.transform(features)
        input_tensor = torch.FloatTensor(features_scaled).unsqueeze(0).to(self.device)

        with torch.no_grad():
            reconstructed = self.model(input_tensor)

        mae = torch.abs(input_tensor - reconstructed)
        contributions = []
        for i, col in enumerate(FEATURE_COLUMNS):
            contrib = float(mae[0, :, i].sum().item())
            contributions.append((col, contrib))

        contributions.sort(key=lambda x: x[1], reverse=True)
        return contributions

    @staticmethod
    def _calculate_severity(anomaly_ratio: float) -> str:
        if anomaly_ratio < 80:
            return "normal"
        elif anomaly_ratio < 100:
            return "warning"
        elif anomaly_ratio <= 130:
            return "anomaly"
        else:
            return "critical"


# Singleton instance
inference_engine = InferenceEngine()
