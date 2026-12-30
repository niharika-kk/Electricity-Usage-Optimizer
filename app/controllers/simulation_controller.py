from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.simulation_service import generate_elapsed_readings

router = APIRouter(prefix="/simulation", tags=["Live Simulation"])


@router.post("/generate")
def generate_simulated_readings(
    db: Session = Depends(get_db),
) -> dict[str, int | str]:
    """Generate today's elapsed simulated meter readings."""

    return generate_elapsed_readings(db)
