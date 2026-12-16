from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from psycopg.errors import UniqueViolation

from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import hash_password
from app.repositories.user import (
    get_user_by_email,
    create_user,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)

from app.schemas.user import UserCreate, UserLogin


class EmailAlreadyExistsError(Exception):
    pass


def register_user(
    db: Session,
    data: UserCreate,
) -> User:

    try:
        existing_user = get_user_by_email(db, data.email)

        if existing_user is not None:
            raise EmailAlreadyExistsError("Email already registered")

        password_hash = hash_password(data.password)

        user = create_user(
            db=db,
            email=data.email,
            password_hash=password_hash,
        )

        db.commit()

        return user

    except IntegrityError as exc:
        db.rollback()

        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "users_email_key"
        ):
            raise EmailAlreadyExistsError(
                "Email already registered"
            ) from exc

        raise

    except Exception:
        db.rollback()
        raise

DUMMY_PASSWORD_HASH = hash_password("transorix-dummy-password")


class InvalidCredentialsError(Exception):
    pass


def login_user(db: Session, data: UserLogin) -> str:
    user = get_user_by_email(db, data.email)

    password_hash = (
        user.password_hash
        if user is not None
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        data.password.get_secret_value(),
        password_hash,
    )

    if user is None or not password_valid or not user.is_active:
        raise InvalidCredentialsError("Invalid email or password")

    return create_access_token(user.id)