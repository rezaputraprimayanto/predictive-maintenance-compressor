"""
Database seed script. Runs on first startup to populate initial data.
"""

import logging
from sqlalchemy.orm import Session
from app.models.models import (
    Equipment, Division, SystemSetting, ModelRegistry,
    RootCauseRule, SimulationState,
)

logger = logging.getLogger(__name__)


def seed_database(db: Session):
    """Seed the database with initial data if not already populated."""

    # Check if already seeded
    existing = db.query(Equipment).filter_by(equipment_code="APU-COMP-001").first()
    if existing:
        logger.info("Database already seeded, skipping.")
        return

    logger.info("Seeding database with initial data...")

    # 1. Equipment
    equipment = Equipment(
        equipment_code="APU-COMP-001",
        equipment_name="MetroPT-3 Air Production Unit Compressor",
        equipment_type="Compressor",
        location="Metro Train Unit",
        status="active",
    )
    db.add(equipment)
    db.flush()

    # 2. Divisions
    divisions = [
        Division(division_name="Operation Division", description="Operations team responsible for daily equipment operation"),
        Division(division_name="Maintenance Division", description="Maintenance team responsible for equipment upkeep and repair"),
        Division(division_name="Reliability Division", description="Reliability engineering team for asset health monitoring"),
        Division(division_name="Supervisor", description="Supervisory team overseeing operations and maintenance"),
    ]
    db.add_all(divisions)

    # 3. System Settings
    system_settings = [
        SystemSetting(setting_key="email_notification_enabled", setting_value="false", setting_type="boolean", description="Enable or disable automated email notifications"),
        SystemSetting(setting_key="pdf_report_enabled", setting_value="true", setting_type="boolean", description="Enable or disable PDF report generation for anomaly events"),
        SystemSetting(setting_key="email_cooldown_minutes", setting_value="30", setting_type="integer", description="Minimum minutes between email notifications"),
        SystemSetting(setting_key="dashboard_refresh_seconds", setting_value="10", setting_type="integer", description="Dashboard auto-refresh interval in seconds"),
        SystemSetting(setting_key="model_inference_seconds", setting_value="100", setting_type="integer", description="Model inference interval in simulated seconds"),
        SystemSetting(setting_key="anomaly_threshold", setting_value="388.02940949999885", setting_type="float", description="Anomaly detection threshold value for reconstruction error"),
        SystemSetting(setting_key="anomaly_ratio_threshold", setting_value="100", setting_type="float", description="Anomaly ratio threshold percentage"),
        SystemSetting(setting_key="min_consecutive_anomaly", setting_value="4", setting_type="integer", description="Minimum consecutive anomaly windows to trigger an event"),
        SystemSetting(setting_key="simulation_speed_multiplier", setting_value="1.0", setting_type="float", description="Simulation speed multiplier"),
        SystemSetting(setting_key="pdf_attach_to_email", setting_value="true", setting_type="boolean", description="Attach PDF report to email notifications"),
    ]
    db.add_all(system_settings)

    # 4. Model Registry
    model_entry = ModelRegistry(
        model_name="LSTM Autoencoder",
        model_version="pytorch-v1",
        model_path="models/lstm_autoencoder_pytorch.pt",
        scaler_path="models/robust_scaler.pkl",
        config_path="models/final_model_deployment_config.json",
        threshold_value=388.02940949999885,
        threshold_percentile=98.5,
        window_size=60,
        stride=10,
        feature_columns="TP2,TP3,H1,DV_pressure,Reservoirs,Oil_temperature,Motor_current",
        is_active=True,
    )
    db.add(model_entry)

    # 5. Root Cause Rules
    rules = [
        RootCauseRule(
            rule_code="RULE-001",
            rule_name="Air Leakage / Pressure Valve Abnormality",
            condition_description="Top variables include TP2 and DV_pressure",
            probable_root_cause="Possible air leakage or pressure valve abnormality.",
            recommended_action="Inspect compressor outlet, discharge valve, pressure valve, and air line.",
            severity="high",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-002",
            rule_name="Reservoir Pressure Instability",
            condition_description="Top variables include TP3 and Reservoirs",
            probable_root_cause="Reservoir pressure instability.",
            recommended_action="Check reservoir pressure line, pressure switch, and pressure regulation system.",
            severity="high",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-003",
            rule_name="Compressor Overload",
            condition_description="Top variables include Motor_current and TP2",
            probable_root_cause="Compressor overload or inefficient pressure build-up.",
            recommended_action="Inspect motor load, compressor mechanical condition, and pressure build-up behavior.",
            severity="high",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-004",
            rule_name="Overheating / Excessive Mechanical Load",
            condition_description="Top variables include Oil_temperature and Motor_current",
            probable_root_cause="Overheating or excessive mechanical load.",
            recommended_action="Check oil cooling, lubrication condition, and motor load.",
            severity="critical",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-005",
            rule_name="General Pressure System Instability",
            condition_description="Top variables include TP2, TP3, and H1",
            probable_root_cause="General pressure system instability.",
            recommended_action="Inspect compressor pressure regulation system and air production cycle.",
            severity="high",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-006",
            rule_name="Discharge Valve Pressure Abnormality",
            condition_description="DV_pressure is the dominant contributor",
            probable_root_cause="Discharge valve pressure abnormality.",
            recommended_action="Inspect discharge valve, pressure sensor, and related pneumatic line.",
            severity="high",
            is_active=True,
        ),
        RootCauseRule(
            rule_code="RULE-DEFAULT",
            rule_name="Unspecified Abnormal Pattern",
            condition_description="Default rule when no specific pattern matches",
            probable_root_cause="Unspecified abnormal operating pattern detected by the LSTM Autoencoder.",
            recommended_action="Review sensor trends, inspect compressor condition, and schedule maintenance inspection.",
            severity="medium",
            is_active=True,
        ),
    ]
    db.add_all(rules)

    # 6. Simulation State
    sim_state = SimulationState(
        equipment_id=equipment.id,
        source_file="data/raw/MetroPT3(AirCompressor).csv",
        current_row_index=0,
        is_running=False,
        speed_multiplier=1.0,
    )
    db.add(sim_state)

    db.commit()
    logger.info("Database seeded successfully.")
