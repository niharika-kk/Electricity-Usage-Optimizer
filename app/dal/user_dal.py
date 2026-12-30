from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interface.repositories.user_repository_interface import (
    UserRepositoryInterface,
)
from app.models.user import User
from app.schemas.user_schema import UserCreate, UserUpdate


class UserDAL(UserRepositoryInterface):
    """SQLAlchemy implementation of the user repository."""

    def __init__(self, db: Session):
        self.db = db

    def create_user(
        self,
        user_data: UserCreate,
        hashed_password: str,
    ) -> User:
        """Create and persist a user with a hashed password."""
        user_data_dict = user_data.model_dump(exclude={"password"})

        user = User(
            **user_data_dict,
            hashed_password=hashed_password,
            consumer_number="PENDING",
            role="user",
            is_active=True,
            is_deleted=False,
        )

        try:
            self.db.add(user)
            self.db.flush()

            user.consumer_number = f"CONSUMER-{user.id:06d}"

            self.db.commit()
            self.db.refresh(user)
            return user

        except Exception:
            self.db.rollback()
            raise

    def get_user_by_email(self, email: str) -> User | None:
        """Retrieve a non-deleted user by email."""
        statement = select(User).where(
            User.email == email,
            User.is_deleted.is_(False),
        )
        return self.db.scalar(statement)

    def get_user_by_id(self, user_id: int) -> User | None:
        """Retrieve a non-deleted user by ID."""
        statement = select(User).where(
            User.id == user_id,
            User.is_deleted.is_(False),
        )
        return self.db.scalar(statement)

    def get_all_users(self) -> list[User]:
        """Retrieve all non-deleted users."""
        statement = select(User).where(User.is_deleted.is_(False)).order_by(User.id)
        return list(self.db.scalars(statement).all())

    def update_user(
        self,
        user: User,
        user_data: UserUpdate,
    ) -> User:
        """Update an existing user."""
        update_data = user_data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(user, field, value)

        try:
            self.db.commit()
            self.db.refresh(user)
            return user

        except Exception:
            self.db.rollback()
            raise

    def delete_user(self, user: User) -> None:
        """Soft-delete a user without removing the database record."""
        try:
            user.is_deleted = True
            user.is_active = False
            user.deleted_at = datetime.now(UTC)

            self.db.commit()
            self.db.refresh(user)
        except Exception:
            self.db.rollback()
            raise

    def deactivate_deleted_users(self) -> int:
        """Mark previously soft-deleted users as inactive."""
        try:
            statement = select(User).where(
                User.is_deleted.is_(True),
                User.is_active.is_(True),
            )

            users = self.db.scalars(statement).all()

            for user in users:
                user.is_active = False

            self.db.commit()
            return len(users)

        except Exception:
            self.db.rollback()
            raise
