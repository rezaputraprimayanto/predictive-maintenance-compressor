"""
Simulation service: streams MetroPT-3 CSV data into the database.
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.models import (
    SensorReading, SimulationState, Equipment, SystemSetting
)
from app.services.inference_service import inference_engine
from app.services.anomaly_service import create_anomaly_event
from app.services.pdf_service import generate_report
from app.services.email_service import send_anomaly_alert

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "TP2", "TP3", "H1", "DV_pressure",
    "Reservoirs", "Oil_temperature", "Motor_current"
]


class SimulationEngine:
    """Manages CSV-based simulation of real-time sensor data."""

    def __init__(self):
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._data: Optional[pd.DataFrame] = None
        self._total_rows = 0
        self._readings_since_inference = 0

    @property
    def is_running(self) -> bool:
        return self._running

    def load_data(self) -> bool:
        """Load the CSV data file."""
        csv_path = settings.get_csv_path()
        if not csv_path.exists():
            logger.error(f"CSV data file not found: {csv_path}")
            return False

        try:
            logger.info(f"Loading CSV data from {csv_path}...")
            self._data = pd.read_csv(
                csv_path,
                parse_dates=["timestamp"],
                usecols=["timestamp"] + FEATURE_COLUMNS,
            )
            self._total_rows = len(self._data)
            logger.info(f"CSV loaded: {self._total_rows} rows")
            return True
        except Exception as e:
            logger.error(f"Failed to load CSV: {e}")
            return False

    def get_total_rows(self) -> int:
        return self._total_rows

    async def start(self):
        """Start the simulation loop."""
        if self._running:
            logger.info("Simulation already running.")
            return

        if self._data is None:
            if not self.load_data():
                logger.error("Cannot start simulation: data not loaded.")
                return

        self._running = True
        # Update DB state
        db = SessionLocal()
        try:
            state = db.query(SimulationState).first()
            if state:
                # Sync speed multiplier from settings
                speed_setting = db.query(SystemSetting).filter_by(setting_key="simulation_speed_multiplier").first()
                if speed_setting:
                    try:
                        state.speed_multiplier = float(speed_setting.setting_value)
                    except ValueError:
                        pass
                state.is_running = True
                state.updated_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()

        self._task = asyncio.create_task(self._run_loop())
        logger.info("Simulation started.")

    async def pause(self):
        """Pause the simulation."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        db = SessionLocal()
        try:
            state = db.query(SimulationState).first()
            if state:
                state.is_running = False
                state.updated_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()

        logger.info("Simulation paused.")

    async def reset(self):
        """Reset the simulation to the beginning."""
        await self.pause()

        db = SessionLocal()
        try:
            state = db.query(SimulationState).first()
            if state:
                state.current_row_index = 0
                state.simulation_time = None
                state.is_running = False
                state.updated_at = datetime.utcnow()
                db.commit()

            # Clear sensor readings
            equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
            if equipment:
                db.query(SensorReading).filter_by(equipment_id=equipment.id).delete()
                db.commit()
        finally:
            db.close()

        self._readings_since_inference = 0
        inference_engine.consecutive_anomaly_count = 0
        inference_engine._anomaly_predictions_buffer.clear()
        logger.info("Simulation reset.")

    def get_status(self, db: Session) -> dict:
        """Get current simulation status."""
        state = db.query(SimulationState).first()
        if not state:
            return {
                "is_running": False,
                "current_row_index": 0,
                "simulation_time": None,
                "speed_multiplier": 1.0,
                "source_file": None,
                "total_rows": self._total_rows,
                "progress_percent": 0,
            }

        progress = (state.current_row_index / self._total_rows * 100) if self._total_rows > 0 else 0

        return {
            "is_running": self._running,
            "current_row_index": state.current_row_index,
            "simulation_time": state.simulation_time.isoformat() if state.simulation_time else None,
            "speed_multiplier": state.speed_multiplier,
            "source_file": state.source_file,
            "total_rows": self._total_rows,
            "progress_percent": round(progress, 2),
        }

    async def _run_loop(self):
        """Main simulation loop."""
        try:
            while self._running:
                db = SessionLocal()
                try:
                    state = db.query(SimulationState).first()
                    if not state:
                        break

                    idx = state.current_row_index
                    if idx >= self._total_rows:
                        logger.info("Simulation reached end of data.")
                        self._running = False
                        state.is_running = False
                        db.commit()
                        break

                    speed = state.speed_multiplier
                    equipment = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
                    if not equipment:
                        break

                    # Get inference interval from settings
                    inference_setting = db.query(SystemSetting).filter_by(
                        setting_key="model_inference_seconds"
                    ).first()
                    inference_interval = int(inference_setting.setting_value) if inference_setting else 100
                    # How many readings between inferences (each reading = 10 simulated seconds)
                    readings_per_inference = max(1, inference_interval // 10)

                    # Read row
                    row = self._data.iloc[idx]

                    reading = SensorReading(
                        equipment_id=equipment.id,
                        timestamp=datetime.utcnow(),
                        TP2=float(row["TP2"]) if pd.notna(row["TP2"]) else None,
                        TP3=float(row["TP3"]) if pd.notna(row["TP3"]) else None,
                        H1=float(row["H1"]) if pd.notna(row["H1"]) else None,
                        DV_pressure=float(row["DV_pressure"]) if pd.notna(row["DV_pressure"]) else None,
                        Reservoirs=float(row["Reservoirs"]) if pd.notna(row["Reservoirs"]) else None,
                        Oil_temperature=float(row["Oil_temperature"]) if pd.notna(row["Oil_temperature"]) else None,
                        Motor_current=float(row["Motor_current"]) if pd.notna(row["Motor_current"]) else None,
                    )
                    db.add(reading)

                    # Update state
                    state.current_row_index = idx + 1
                    state.simulation_time = reading.timestamp
                    state.updated_at = datetime.utcnow()
                    db.commit()

                    self._readings_since_inference += 1

                    # Run inference at configured interval
                    if self._readings_since_inference >= readings_per_inference:
                        self._readings_since_inference = 0
                        await self._run_inference_cycle(db)

                finally:
                    db.close()

                # Sleep based on speed multiplier
                # Real interval between readings is 10 seconds, scaled by speed
                sleep_time = 10.0 / max(speed, 0.1)
                # Cap minimum sleep to prevent overwhelming
                sleep_time = max(sleep_time, 0.01)
                await asyncio.sleep(sleep_time)

        except asyncio.CancelledError:
            logger.info("Simulation loop cancelled.")
        except Exception as e:
            logger.error(f"Simulation error: {e}", exc_info=True)
            self._running = False

    async def _run_inference_cycle(self, db: Session):
        """Run one inference + anomaly detection cycle."""
        try:
            # Get min consecutive setting
            min_consec_setting = db.query(SystemSetting).filter_by(
                setting_key="min_consecutive_anomaly"
            ).first()
            min_consecutive = int(min_consec_setting.setting_value) if min_consec_setting else 4

            prediction = inference_engine.run_inference(db)
            if not prediction:
                return

            # Check if we should create an anomaly event
            if (
                inference_engine.get_consecutive_count() >= min_consecutive
                and len(inference_engine.get_anomaly_buffer()) >= min_consecutive
            ):
                event = create_anomaly_event(
                    inference_engine.get_anomaly_buffer(), db
                )

                if event:
                    # Generate PDF if enabled
                    pdf_setting = db.query(SystemSetting).filter_by(
                        setting_key="pdf_report_enabled"
                    ).first()
                    if pdf_setting and pdf_setting.setting_value.lower() == "true":
                        generate_report(event.id, db)

                    # Send email if enabled
                    try:
                        await send_anomaly_alert(event.id, db)
                    except Exception as e:
                        logger.error(f"Failed to send anomaly alert email: {e}")

                    # Clear buffer after event creation
                    inference_engine.clear_anomaly_buffer()

        except Exception as e:
            logger.error(f"Inference cycle error: {e}", exc_info=True)


# Singleton instance
simulation_engine = SimulationEngine()
