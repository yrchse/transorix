from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.schemas.user import UserLogin, TokenResponse
from app.services.auth import login_user, InvalidCredentialsError
from app.db.session import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services.auth import (
    register_user,
    EmailAlreadyExistsError,
)
from app.dependencies.auth import get_current_user
from app.models.user import User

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

@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def login(
    data: UserLogin,
    db: Session = Depends(get_db),
) -> TokenResponse:

    try:
        access_token = login_user(db, data)

        return TokenResponse(
            access_token=access_token
        )

    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> User:

    return current_user