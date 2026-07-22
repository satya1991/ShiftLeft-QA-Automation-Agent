from sqlalchemy.orm import Session

from app.core.security import (
    verify_password,
    create_access_token,
)
from app.repositories.user_repository import user_repository
from app.schemas.auth import TokenResponse


class AuthService:
    """
    Business logic for authentication.
    """

    def login(
        self,
        db: Session,
        email: str,
        password: str,
    ) -> TokenResponse:

        user = user_repository.get_by_email(
            db,
            email,
        )

        if not user:
            raise ValueError(
                "Invalid email or password"
            )

        if not verify_password(
            password,
            user.password,
        ):
            raise ValueError(
                "Invalid email or password"
            )

        access_token = create_access_token(
            data={
                "sub": user.email,
                "role": user.role,
            }
        )

        return TokenResponse(
            access_token=access_token
        )


auth_service = AuthService()