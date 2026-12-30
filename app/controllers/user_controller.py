from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_user_repository
from app.interface.repositories.user_repository_interface import (
    UserRepositoryInterface,
)
from app.models.user import User
from app.schemas.user_schema import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)
from app.security import (
    create_access_token,
    get_current_admin,
    get_current_user,
)
from app.services.user_service import UserService

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_admin: User = Depends(get_current_admin),
) -> UserResponse:
    service = UserService(user_repository)

    try:
        user = service.create_user(user_data)
        return cast(UserResponse, user)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email or consumer number may already exist.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create the user.",
        ) from exc


@router.post("/login", response_model=TokenResponse)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
) -> TokenResponse:
    try:
        # OAuth2 uses "username" for the email field.
        login_data = UserLogin(
            email=form_data.username,
            password=form_data.password,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    service = UserService(user_repository)
    user = service.login_user(login_data)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password, or account is inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(user.id)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )


@router.get(
    "/",
    response_model=list[UserResponse],
)
def get_all_users(
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_user: Any = Depends(get_current_admin),
) -> list[UserResponse]:
    service = UserService(user_repository)
    users = service.get_all_users()
    return cast(list[UserResponse], users)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: Any = Depends(get_current_user),
) -> UserResponse:
    """Return the profile of the currently authenticated user."""
    return cast(UserResponse, current_user)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
)
def get_user(
    user_id: int,
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_user: Any = Depends(get_current_user),
) -> UserResponse:
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own user profile.",
        )

    service = UserService(user_repository)
    user = service.get_user_by_id(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return cast(UserResponse, user)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_user: Any = Depends(get_current_user),
) -> UserResponse:
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own profile.",
        )

    service = UserService(user_repository)

    try:
        user = service.update_user(user_id, user_data)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        return cast(UserResponse, user)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The updated email may already belong to another user.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update the user.",
        ) from exc


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_user: Any = Depends(get_current_user),
) -> Response:
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own account.",
        )

    service = UserService(user_repository)

    try:
        deleted = service.delete_user(user_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        return Response(
            status_code=status.HTTP_204_NO_CONTENT,
        )

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete the user.",
        ) from exc


@router.patch(
    "/deactivate-deleted", status_code=status.HTTP_200_OK, include_in_schema=False
)
def deactivate_deleted_users(
    user_repository: UserRepositoryInterface = Depends(get_user_repository),
    current_user: Any = Depends(get_current_admin),
) -> dict[str, int | str]:
    """Mark previously soft-deleted users as inactive."""
    service = UserService(user_repository)
    updated_count = service.deactivate_deleted_users()

    return {
        "message": "Deleted users marked as inactive",
        "updated_count": updated_count,
    }
