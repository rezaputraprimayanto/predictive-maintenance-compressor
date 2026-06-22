"""
SQLAlchemy ORM models for the RADAR system.
All 15 database tables defined here.
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text,
    ForeignKey, Index
)
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


class Equipment(Base):
    __tablename__ = "equipments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    equipment_code = Column(String(50), unique=True, nullable=False, index=True)
    equipment_name = Column(String(200), nullable=False)
    equipment_type = Column(String(100), nullable=False)
    location = Column(String(200), nullable=True)
    status = Column(String(20), nullable=False, default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sensor_readings = relationship("SensorReading", back_populates="equipment")
    predictions = relationship("ModelPrediction", back_populates="equipment")
    anomaly_events = relationship("AnomalyEvent", back_populates="equipment")
    simulation_state = relationship("SimulationState", back_populates="equipment", uselist=False)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    TP2 = Column(Float, nullable=True)
    TP3 = Column(Float, nullable=True)
    H1 = Column(Float, nullable=True)
    DV_pressure = Column(Float, nullable=True)
    Reservoirs = Column(Float, nullable=True)
    Oil_temperature = Column(Float, nullable=True)
    Motor_current = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="sensor_readings")

    __table_args__ = (
        Index("ix_sensor_readings_equip_time", "equipment_id", "timestamp"),
    )


class ModelPrediction(Base):
    __tablename__ = "model_predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id"), nullable=False)
    prediction_time = Column(DateTime, nullable=False, index=True)
    window_start_time = Column(DateTime, nullable=True)
    window_end_time = Column(DateTime, nullable=True)
    reconstruction_error = Column(Float, nullable=False)
    threshold_value = Column(Float, nullable=False)
    anomaly_ratio = Column(Float, nullable=False)
    is_anomaly = Column(Boolean, nullable=False, default=False)
    consecutive_count = Column(Integer, nullable=False, default=0)
    severity = Column(String(20), nullable=True)
    model_name = Column(String(100), nullable=True)
    model_version = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="predictions")
    event_links = relationship("AnomalyEventPrediction", back_populates="prediction")


class AnomalyEvent(Base):
    __tablename__ = "anomaly_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id"), nullable=False)
    event_code = Column(String(50), unique=True, nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    peak_time = Column(DateTime, nullable=True)
    max_anomaly_ratio = Column(Float, nullable=True)
    mean_anomaly_ratio = Column(Float, nullable=True)
    max_reconstruction_error = Column(Float, nullable=True)
    severity = Column(String(20), nullable=True)
    status = Column(String(20), nullable=False, default="active")
    is_email_sent = Column(Boolean, default=False)
    is_pdf_generated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="anomaly_events")
    prediction_links = relationship("AnomalyEventPrediction", back_populates="anomaly_event")
    contributions = relationship("SensorContribution", back_populates="anomaly_event")
    diagnoses = relationship("AnomalyDiagnosis", back_populates="anomaly_event")
    email_logs = relationship("EmailNotificationLog", back_populates="anomaly_event")
    pdf_reports = relationship("PdfReport", back_populates="anomaly_event")


class AnomalyEventPrediction(Base):
    __tablename__ = "anomaly_event_predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_event_id = Column(Integer, ForeignKey("anomaly_events.id"), nullable=False)
    prediction_id = Column(Integer, ForeignKey("model_predictions.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    anomaly_event = relationship("AnomalyEvent", back_populates="prediction_links")
    prediction = relationship("ModelPrediction", back_populates="event_links")


class SensorContribution(Base):
    __tablename__ = "sensor_contributions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_event_id = Column(Integer, ForeignKey("anomaly_events.id"), nullable=False)
    sensor_name = Column(String(50), nullable=False)
    contribution_score = Column(Float, nullable=False)
    contribution_rank = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    anomaly_event = relationship("AnomalyEvent", back_populates="contributions")


class RootCauseRule(Base):
    __tablename__ = "root_cause_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_code = Column(String(20), unique=True, nullable=False)
    rule_name = Column(String(200), nullable=False)
    condition_description = Column(Text, nullable=True)
    probable_root_cause = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    severity = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    diagnoses = relationship("AnomalyDiagnosis", back_populates="rule")


class AnomalyDiagnosis(Base):
    __tablename__ = "anomaly_diagnosis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_event_id = Column(Integer, ForeignKey("anomaly_events.id"), nullable=False)
    rule_id = Column(Integer, ForeignKey("root_cause_rules.id"), nullable=True)
    probable_root_cause = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    confidence_level = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    anomaly_event = relationship("AnomalyEvent", back_populates="diagnoses")
    rule = relationship("RootCauseRule", back_populates="diagnoses")


class Division(Base):
    __tablename__ = "divisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    division_name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    email_recipients = relationship("EmailRecipient", back_populates="division")


class EmailRecipient(Base):
    __tablename__ = "email_recipients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True)
    recipient_name = Column(String(200), nullable=False)
    recipient_email = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    division = relationship("Division", back_populates="email_recipients")


class EmailNotificationLog(Base):
    __tablename__ = "email_notification_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_event_id = Column(Integer, ForeignKey("anomaly_events.id"), nullable=False)
    recipient_email = Column(String(200), nullable=False)
    subject = Column(String(500), nullable=True)
    status = Column(String(20), nullable=False, default="pending")
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    anomaly_event = relationship("AnomalyEvent", back_populates="email_logs")


class PdfReport(Base):
    __tablename__ = "pdf_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_event_id = Column(Integer, ForeignKey("anomaly_events.id"), nullable=False)
    report_code = Column(String(100), unique=True, nullable=False)
    file_path = Column(String(500), nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    is_email_attached = Column(Boolean, default=False)

    anomaly_event = relationship("AnomalyEvent", back_populates="pdf_reports")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    setting_key = Column(String(100), unique=True, nullable=False, index=True)
    setting_value = Column(String(500), nullable=False)
    setting_type = Column(String(20), nullable=False, default="string")
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(200), nullable=False)
    model_version = Column(String(50), nullable=False)
    model_path = Column(String(500), nullable=False)
    scaler_path = Column(String(500), nullable=True)
    config_path = Column(String(500), nullable=True)
    threshold_value = Column(Float, nullable=False)
    threshold_percentile = Column(Float, nullable=True)
    window_size = Column(Integer, nullable=False, default=60)
    stride = Column(Integer, nullable=False, default=10)
    feature_columns = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SimulationState(Base):
    __tablename__ = "simulation_state"

    id = Column(Integer, primary_key=True, autoincrement=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id"), nullable=False)
    source_file = Column(String(500), nullable=True)
    current_row_index = Column(Integer, nullable=False, default=0)
    simulation_time = Column(DateTime, nullable=True)
    is_running = Column(Boolean, default=False)
    speed_multiplier = Column(Float, default=1.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="simulation_state")
