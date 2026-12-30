from abc import ABC, abstractmethod

from app.models.user import User
from app.schemas.user_schema import UserCreate, UserLogin, UserUpdate


class UserServiceInterface(ABC):
    """Contract for user-related business operations."""

    @abstractmethod
    def create_user(self, user_data: UserCreate) -> User:
        """Create a new user."""

    @abstractmethod
    def login_user(self, login_data: UserLogin) -> User | None:
        """Authenticate a user."""

    @abstractmethod
    def get_user_by_id(self, user_id: int) -> User | None:
        """Retrieve a user by ID."""

    @abstractmethod
    def get_all_users(self) -> list[User]:
        """Retrieve all users."""

    @abstractmethod
    def update_user(
        self,
        user_id: int,
        user_data: UserUpdate,
    ) -> User | None:
        """Update an existing user."""

    @abstractmethod
    def delete_user(self, user_id: int) -> bool:
        """Delete a user."""

    @abstractmethod
    def deactivate_deleted_users(self) -> int:
        """Mark previously soft-deleted users as inactive."""
