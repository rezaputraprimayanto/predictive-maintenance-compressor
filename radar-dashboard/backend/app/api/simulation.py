"""
Simulation control API endpoints.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.schemas import SimulationStatusOut, SimulationControlResponse
from app.services.simulation_service import simulation_engine

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])


@router.post("/start", response_model=SimulationControlResponse)
async def start_simulation(db: Session = Depends(get_db)):
    """Start the simulation."""
    await simulation_engine.start()
    status_data = simulation_engine.get_status(db)
    status = SimulationStatusOut(**status_data)
    return SimulationControlResponse(
        success=True,
        message="Simulation started.",
        status=status,
    )


@router.post("/pause", response_model=SimulationControlResponse)
async def pause_simulation(db: Session = Depends(get_db)):
    """Pause the simulation."""
    await simulation_engine.pause()
    status_data = simulation_engine.get_status(db)
    status = SimulationStatusOut(**status_data)
    return SimulationControlResponse(
        success=True,
        message="Simulation paused.",
        status=status,
    )


@router.post("/reset", response_model=SimulationControlResponse)
async def reset_simulation(db: Session = Depends(get_db)):
    """Reset the simulation."""
    await simulation_engine.reset()
    status_data = simulation_engine.get_status(db)
    status = SimulationStatusOut(**status_data)
    return SimulationControlResponse(
        success=True,
        message="Simulation reset.",
        status=status,
    )


@router.get("/status", response_model=SimulationStatusOut)
def get_simulation_status(db: Session = Depends(get_db)):
    """Get current simulation status."""
    status_data = simulation_engine.get_status(db)
    return SimulationStatusOut(**status_data)
