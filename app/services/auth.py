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