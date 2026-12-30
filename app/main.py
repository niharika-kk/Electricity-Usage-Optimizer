import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.controllers.anomaly_controller import router as anomaly_router
from app.controllers.bill_controller import router as bill_router
from app.controllers.forecast_controller import router as forecast_router
from app.controllers.live_consumption_controller import (
    router as live_consumption_router,
)
from app.controllers.meter_controller import router as meter_router
from app.controllers.service_connection_controller import (
    router as service_connection_router,
)
from app.controllers.simulation_controller import router as simulation_router
from app.controllers.tariff_controller import router as tariff_router
from app.controllers.user_controller import router as user_router
from app.database import Base, engine
from app.ml.model_loader import (
    load_anomaly_baselines,
    load_anomaly_models,
    load_model,
)
from app.services.historical_archival_scheduler import (
    run_historical_archival_scheduler,
)
from app.services.monthly_billing_scheduler import (
    run_monthly_billing_scheduler,
)
from app.services.simulation_scheduler import run_simulation_scheduler
from app.utils.logger import configure_logging

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load models and start background schedulers."""

    app.state.ml_model = load_model()
    app.state.anomaly_models = load_anomaly_models()
    app.state.anomaly_baselines = load_anomaly_baselines()

    logger.info("Forecasting model loaded successfully")
    logger.info("Anomaly detection models loaded successfully")
    logger.info("Anomaly detection baselines loaded successfully")

    simulation_task = asyncio.create_task(run_simulation_scheduler())
    archival_task = asyncio.create_task(run_historical_archival_scheduler())
    monthly_billing_task = asyncio.create_task(run_monthly_billing_scheduler())
    logger.info("Live simulation scheduler started")
    logger.info("Historical archival scheduler started")
    logger.info("Monthly billing scheduler started")
    try:
        yield
    finally:
        simulation_task.cancel()
        archival_task.cancel()
        monthly_billing_task.cancel()

        await asyncio.gather(
            simulation_task,
            archival_task,
            monthly_billing_task,
            return_exceptions=True,
        )

        logger.info("Background schedulers stopped")


app = FastAPI(
    title="Electricity Usage Optimizer",
    description="An API to optimize household electricity usage and bills.",
    version="1.0.0",
    lifespan=lifespan,
)

Base.metadata.create_all(bind=engine)

# Register API routers
app.include_router(anomaly_router)
app.include_router(bill_router)
app.include_router(tariff_router)
app.include_router(user_router)
app.include_router(meter_router)
app.include_router(forecast_router)
app.include_router(simulation_router)
app.include_router(service_connection_router)
app.include_router(live_consumption_router)

logger.info("Electricity Usage Optimizer application initialized")


@app.get("/")
def home() -> dict[str, str]:
    """Return the API welcome message."""
    logger.info("Home endpoint accessed")
    return {"message": "Welcome to Electricity Usage Optimizer!"}


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return the API health status."""
    logger.info("Health check endpoint accessed")
    return {"status": "healthy"}
