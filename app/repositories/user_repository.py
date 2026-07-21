from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:

    def get_by_email(self, db: Session, email: str) -> User | None:
        """
        Fetch a user by email.
        """
        stmt = select(User).where(User.email == email)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_username(self, db: Session, username: str) -> User | None:
        """
        Fetch a user by username.
        """
        stmt = select(User).where(User.username == username)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_id(self, db: Session, user_id: int) -> User | None:
        """
        Fetch a user by ID.
        """
        stmt = select(User).where(User.id == user_id)
        return db.execute(stmt).scalar_one_or_none()

    def create(self, db: Session, user: User) -> User:
        """
        Save a new user.
        """
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


user_repository = UserRepository()