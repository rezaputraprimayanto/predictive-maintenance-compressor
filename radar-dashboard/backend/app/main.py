"""
RADAR - Rapid Anomaly Detection & Asset Reliability
FastAPI application entry point.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings
from app.db.database import create_tables, SessionLocal
from app.db.seed import seed_database
from app.services.inference_service import inference_engine
from app.services.simulation_service import simulation_engine

from app.api.dashboard import router as dashboard_router
from app.api.sensors import router as sensors_router
from app.api.predictions import router as predictions_router
from app.api.anomalies import router as anomalies_router
from app.api.reports import router as reports_router
from app.api.email import router as email_router
from app.api.settings import router as settings_router
from app.api.simulation import router as simulation_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info("=" * 60)
    logger.info("RADAR - Rapid Anomaly Detection & Asset Reliability")
    logger.info("Starting up...")
    logger.info("=" * 60)

    # Create database tables
    create_tables()
    logger.info("Database tables created/verified.")

    # Seed data
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    # Load ML model
    inference_engine.load_model()

    # Pre-load simulation data
    simulation_engine.load_data()

    # Mount reports directory as static files
    reports_dir = settings.get_reports_dir()
    if reports_dir.exists():
        app.mount(
            "/static/reports",
            StaticFiles(directory=str(reports_dir)),
            name="reports",
        )

    logger.info("Application startup complete.")

    yield

    # Shutdown
    logger.info("Shutting down...")
    if simulation_engine.is_running:
        await simulation_engine.pause()
    logger.info("Application shutdown complete.")


# Create FastAPI app
app = FastAPI(
    title="RADAR API",
    description="Rapid Anomaly Detection & Asset Reliability - Predictive Maintenance Monitoring",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(dashboard_router)
app.include_router(sensors_router)
app.include_router(predictions_router)
app.include_router(anomalies_router)
app.include_router(reports_router)
app.include_router(email_router)
app.include_router(settings_router)
app.include_router(simulation_router)


@app.get("/")
def root():
    return {
        "name": "RADAR API",
        "description": "Rapid Anomaly Detection & Asset Reliability",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": inference_engine.is_loaded,
    }
