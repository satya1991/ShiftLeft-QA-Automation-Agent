from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import user_repository
from app.schemas.user import UserCreate


class UserService:

    def create_user(
        self,
        db: Session,
        user_data: UserCreate,
    ) -> User:
        """
        Register a new user.
        """

      
        existing_email = user_repository.get_by_email(
            db,
            user_data.email,
        )

        if existing_email:
            raise ValueError(
                "Email already registered."
            )

       
        existing_username = user_repository.get_by_username(
            db,
            user_data.username,
        )

        if existing_username:
            raise ValueError(
                "Username already exists."
            )

     
        hashed_password = hash_password(
            user_data.password
        )


        user = User(
            username=user_data.username,
            email=user_data.email,
            password=hashed_password,
            role="USER",
            is_active=True,
        )

       
        return user_repository.create(
            db,
            user,
        )

    def get_user_by_email(
        self,
        db: Session,
        email: str,
    ) -> User | None:
        return user_repository.get_by_email(
            db,
            email,
        )

    def get_user_by_id(
        self,
        db: Session,
        user_id: int,
    ) -> User | None:
        return user_repository.get_by_id(
            db,
            user_id,
        )


user_service = UserService()