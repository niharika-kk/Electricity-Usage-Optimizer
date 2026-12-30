from abc import ABC, abstractmethod

from app.models.user import User
from app.schemas.user_schema import UserCreate, UserUpdate


class UserRepositoryInterface(ABC):
    """Contract for user data access operations."""

    @abstractmethod
    def create_user(
        self,
        user_data: UserCreate,
        hashed_password: str,
    ) -> User:
        """Create and persist a user with a hashed password."""

    @abstractmethod
    def get_user_by_email(self, email: str) -> User | None:
        """Retrieve a non-deleted user by email."""

    @abstractmethod
    def get_user_by_id(self, user_id: int) -> User | None:
        """Retrieve a non-deleted user by ID."""

    @abstractmethod
    def get_all_users(self) -> list[User]:
        """Retrieve all non-deleted users."""

    @abstractmethod
    def update_user(
        self,
        user: User,
        user_data: UserUpdate,
    ) -> User:
        """Update an existing user."""

    @abstractmethod
    def delete_user(self, user: User) -> None:
        """Soft-delete an existing user."""

    @abstractmethod
    def deactivate_deleted_users(self) -> int:
        """Mark previously soft-deleted users as inactive."""
