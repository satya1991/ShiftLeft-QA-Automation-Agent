from typing import Annotated

from fastapi import Depends,HTTPException,status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.dependancies.database import get_db
from app.repositories.user_repository import user_repository

oauth2_scheme=OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)

def get_current_user(
        token:Annotated[str,Depends(oauth2_scheme)],
        db:Session=Depends(get_db)
):
    """
    Validate JWT and return the authenticated user.
    """

    credentials_exception=HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate":"Bearer"},
    )

    try:
        payload=decode_access_token(token)

        email=payload.get("sub")

        if email is None:
            raise credentials_exception
        
    except JWTError:
        raise credentials_exception
    
    user=user_repository.get_by_email(
        db,
        email,
    )

    if user is None:
        raise credentials_exception
    
    return user