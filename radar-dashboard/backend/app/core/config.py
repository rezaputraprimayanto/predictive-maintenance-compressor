"""
Application configuration loaded from environment variables.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # Database
    DATABASE_URL: str = "sqlite:///./storage/radar.db"

    # Model paths (relative to backend directory)
    MODEL_PATH: str = "../../models/lstm_autoencoder_pytorch.pt"
    SCALER_PATH: str = "../../models/robust_scaler.pkl"
    CONFIG_PATH: str = "../../models/final_model_deployment_config.json"

    # Data path
    CSV_DATA_PATH: str = "../../data/raw/MetroPT3(AirCompressor).csv"

    # SMTP Configuration
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_SENDER: str = ""
    SMTP_USE_TLS: bool = True

    # Frontend URL
    FRONTEND_URL: str = "http://localhost:3000"

    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Base directory for resolving relative paths
    BASE_DIR: str = str(Path(__file__).resolve().parent.parent.parent)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    def get_model_path(self) -> Path:
        return Path(self.BASE_DIR) / self.MODEL_PATH

    def get_scaler_path(self) -> Path:
        return Path(self.BASE_DIR) / self.SCALER_PATH

    def get_config_path(self) -> Path:
        return Path(self.BASE_DIR) / self.CONFIG_PATH

    def get_csv_path(self) -> Path:
        return Path(self.BASE_DIR) / self.CSV_DATA_PATH

    def get_reports_dir(self) -> Path:
        reports_dir = Path(self.BASE_DIR) / "storage" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        return reports_dir

    def get_logs_dir(self) -> Path:
        logs_dir = Path(self.BASE_DIR) / "storage" / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        return logs_dir


settings = Settings()
