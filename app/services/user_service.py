import logging

from app.interface.repositories.user_repository_interface import (
    UserRepositoryInterface,
)
from app.interface.services.user_service_interface import (
    UserServiceInterface,
)
from app.models.user import User
from app.schemas.user_schema import UserCreate, UserLogin, UserUpdate
from app.utils.password import hash_password, verify_password

logger = logging.getLogger(__name__)


class UserService(UserServiceInterface):
    """Handle user business logic."""

    def __init__(self, user_repository: UserRepositoryInterface):
        self.user_repository = user_repository

    def create_user(self, user_data: UserCreate) -> User:
        """Hash the password before asking the repository to save the user."""
        logger.info("Creating user")

        hashed_password = hash_password(user_data.password)

        user = self.user_repository.create_user(
            user_data,
            hashed_password,
        )

        logger.info("User created successfully: user_id=%s", user.id)
        return user

    def login_user(self, login_data: UserLogin) -> User | None:
        """Authenticate an active, non-deleted user."""
        logger.info("User login attempt")

        user = self.user_repository.get_user_by_email(login_data.email)

        if user is None:
            logger.warning("Login failed: user not found")
            return None

        if not user.is_active or user.is_deleted:
            logger.warning("Login failed: user is inactive or deleted")
            return None

        if not user.hashed_password:
            logger.warning("Login failed: password hash is unavailable")
            return None

        if not verify_password(
            login_data.password,
            user.hashed_password,
        ):
            logger.warning("Login failed: invalid credentials")
            return None

        logger.info("User login successful: user_id=%s", user.id)
        return user

    def get_user_by_id(self, user_id: int) -> User | None:
        """Retrieve a user by ID."""
        logger.info("Retrieving user: user_id=%s", user_id)

        user = self.user_repository.get_user_by_id(user_id)

        if user is None:
            logger.warning("User not found: user_id=%s", user_id)

        return user

    def get_all_users(self) -> list[User]:
        """Retrieve all users."""
        logger.info("Retrieving all users")

        users = self.user_repository.get_all_users()

        logger.info("Retrieved %s users", len(users))
        return users

    def update_user(
        self,
        user_id: int,
        user_data: UserUpdate,
    ) -> User | None:
        """Update an existing user."""
        logger.info("Updating user: user_id=%s", user_id)

        user = self.user_repository.get_user_by_id(user_id)

        if user is None:
            logger.warning("Cannot update: user not found: user_id=%s", user_id)
            return None

        updated_user = self.user_repository.update_user(user, user_data)

        logger.info("User updated successfully: user_id=%s", user_id)
        return updated_user

    def delete_user(self, user_id: int) -> bool:
        """Delete an existing user."""
        logger.info("Deleting user: user_id=%s", user_id)

        user = self.user_repository.get_user_by_id(user_id)

        if user is None:
            logger.warning("Cannot delete: user not found: user_id=%s", user_id)
            return False

        self.user_repository.delete_user(user)

        logger.info("User deleted successfully: user_id=%s", user_id)
        return True

    def deactivate_deleted_users(self) -> int:
        """Mark previously soft-deleted users as inactive."""
        return self.user_repository.deactivate_deleted_users()
