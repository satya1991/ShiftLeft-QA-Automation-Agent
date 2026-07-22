from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.dependancies.database import get_db
from app.schemas.user import UserCreate
from app.schemas.user import UserResponse
from app.services.user_service import user_service
from app.dependancies.auth import get_current_user

router=APIRouter(
    prefix="/users",
    tags=["Users"]
)

@router.get("/me",
            response_model=UserResponse,
            )
def get_me(
    current_user=Depends(get_current_user),
):
    """
    Return the currently authenticated user.
    """

    return current_user

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register_user(
    user:UserCreate,
    db:Session=Depends(get_db)
):
    try:
        return user_service.create_user(
            db,
            user
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )