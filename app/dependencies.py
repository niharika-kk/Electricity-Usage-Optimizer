from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.dal.bill_dal import BillDAL
from app.dal.forecast_dal import ForecastDAL
from app.dal.meter_dal import MeterDAL
from app.dal.meter_reading_dal import MeterReadingDAL
from app.dal.service_connection_dal import ServiceConnectionDAL
from app.dal.tariff_dal import TariffDAL
from app.dal.user_dal import UserDAL
from app.database import get_db
from app.interface.repositories.bill_repository_interface import (
    BillRepositoryInterface,
)
from app.interface.repositories.meter_reading_repository_interface import (
    MeterReadingRepositoryInterface,
)
from app.interface.repositories.meter_repository_interface import (
    MeterRepositoryInterface,
)
from app.interface.repositories.service_connection_repository_interface import (
    ServiceConnectionRepositoryInterface,
)
from app.interface.repositories.tariff_repository_interface import (
    TariffRepositoryInterface,
)
from app.interface.repositories.user_repository_interface import (
    UserRepositoryInterface,
)
from app.services.bill_service import BillService
from app.services.forecast_service import ForecastService
from app.services.user_service import UserService


def get_user_repository(
    db: Session = Depends(get_db),
) -> UserRepositoryInterface:
    """Provide the repository implementation for user operations."""
    return UserDAL(db)


def get_user_service(
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
) -> UserService:
    """Provide the service for user business operations."""
    return UserService(user_repository)


def get_bill_repository(
    db: Session = Depends(get_db),
) -> BillRepositoryInterface:
    """Provide the repository implementation for bill operations."""
    return BillDAL(db)


def get_service_connection_repository(
    db: Session = Depends(get_db),
) -> ServiceConnectionRepositoryInterface:
    """Provide the repository implementation for service connections."""
    return ServiceConnectionDAL(db)


def get_tariff_repository(
    db: Session = Depends(get_db),
) -> TariffRepositoryInterface:
    """Provide the repository implementation for tariff operations."""
    return TariffDAL(db)


def get_meter_repository(
    db: Session = Depends(get_db),
) -> MeterRepositoryInterface:
    """Provide the repository implementation for meter operations."""
    return MeterDAL(db)


def get_meter_reading_repository(
    db: Session = Depends(get_db),
) -> MeterReadingRepositoryInterface:
    """Provide the repository implementation for meter reading operations."""
    return MeterReadingDAL(db)


def get_bill_service(
    bill_repository: BillRepositoryInterface = Depends(get_bill_repository),
    service_connection_repository: ServiceConnectionRepositoryInterface = Depends(
        get_service_connection_repository
    ),
    tariff_repository: TariffRepositoryInterface = Depends(get_tariff_repository),
    meter_repository: MeterRepositoryInterface = Depends(get_meter_repository),
    meter_reading_repository: MeterReadingRepositoryInterface = Depends(
        get_meter_reading_repository
    ),
) -> BillService:
    """Provide the service for bill generation and retrieval."""
    return BillService(
        bill_repository,
        service_connection_repository,
        tariff_repository,
        meter_repository,
        meter_reading_repository,
    )


def get_forecast_service(
    request: Request,
    db: Session = Depends(get_db),
    meter_repository: MeterRepositoryInterface = Depends(get_meter_repository),
    service_connection_repository: ServiceConnectionRepositoryInterface = Depends(
        get_service_connection_repository
    ),
    tariff_repository: TariffRepositoryInterface = Depends(get_tariff_repository),
    bill_service: BillService = Depends(get_bill_service),
) -> ForecastService:
    """Provide the service for electricity consumption forecasting."""

    model = request.app.state.ml_model

    forecast_dal = ForecastDAL(db)

    return ForecastService(
        forecast_dal=forecast_dal,
        model=model,
        meter_repository=meter_repository,
        service_connection_repository=service_connection_repository,
        tariff_repository=tariff_repository,
        bill_service=bill_service,
    )
