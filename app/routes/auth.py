from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services.auth import (
    register_user,
    EmailAlreadyExistsError,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
def register(
    data: UserCreate,
    db: Session = Depends(get_db),
):
    try:
        return register_user(db, data)

    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        ) from exc