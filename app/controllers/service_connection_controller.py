from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.dal.service_connection_dal import ServiceConnectionDAL
from app.database import get_db
from app.models.service_connection import ServiceConnection
from app.schemas.service_connection_schema import (
    ServiceConnectionCreate,
    ServiceConnectionResponse,
    ServiceConnectionUpdate,
)
from app.security import get_current_user
from app.services.service_connection_service import ServiceConnectionService

router = APIRouter(
    prefix="/service-connections",
    tags=["Service Connections"],
)


def get_service_connection_service(
    db: Annotated[Session, Depends(get_db)],
) -> ServiceConnectionService:
    """Create the service with its database repository."""
    repository = ServiceConnectionDAL(db)
    return ServiceConnectionService(repository)


def to_service_connection_response(
    connection: ServiceConnection,
) -> ServiceConnectionResponse:
    """Convert a database model into an API response schema."""
    return ServiceConnectionResponse.model_validate(connection)


@router.post(
    "/",
    response_model=ServiceConnectionResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_service_connection(
    connection_data: ServiceConnectionCreate,
    service: Annotated[
        ServiceConnectionService,
        Depends(get_service_connection_service),
    ],
    db: Annotated[Session, Depends(get_db)],
    current_user: Any = Depends(get_current_user),
) -> ServiceConnectionResponse:
    """Create a service connection for the authenticated user."""
    try:
        connection = service.create_connection(
            user_id=current_user.id,
            consumer_number=connection_data.consumer_number,
            service_address=connection_data.service_address,
            connection_type=connection_data.connection_type,
        )
        return to_service_connection_response(connection)

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This consumer number may already be registered.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create the service connection.",
        ) from exc


@router.get(
    "/",
    response_model=list[ServiceConnectionResponse],
    include_in_schema=False,
)
def get_my_service_connections(
    service: Annotated[
        ServiceConnectionService,
        Depends(get_service_connection_service),
    ],
    current_user: Any = Depends(get_current_user),
) -> list[ServiceConnectionResponse]:
    """List service connections belonging to the authenticated user."""
    connections = service.get_user_connections(current_user.id)
    return [to_service_connection_response(connection) for connection in connections]


@router.get(
    "/{connection_id}",
    response_model=ServiceConnectionResponse,
    include_in_schema=False,
)
def get_service_connection(
    connection_id: int,
    service: Annotated[
        ServiceConnectionService,
        Depends(get_service_connection_service),
    ],
    current_user: Any = Depends(get_current_user),
) -> ServiceConnectionResponse:
    """Retrieve one of the authenticated user's service connections."""
    connection = service.get_connection(connection_id, current_user.id)

    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service connection not found.",
        )

    return to_service_connection_response(connection)


@router.patch(
    "/{connection_id}",
    response_model=ServiceConnectionResponse,
    include_in_schema=False,
)
def update_service_connection(
    connection_id: int,
    update_data: ServiceConnectionUpdate,
    service: Annotated[
        ServiceConnectionService,
        Depends(get_service_connection_service),
    ],
    current_user: Any = Depends(get_current_user),
) -> ServiceConnectionResponse:
    """Update permitted fields on the authenticated user's connection."""
    updates = update_data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )

    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Updated fields cannot be null.",
        )

    connection = service.update_connection(
        connection_id=connection_id,
        user_id=current_user.id,
        updates=updates,
    )

    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service connection not found.",
        )

    return to_service_connection_response(connection)
