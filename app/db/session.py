from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import AppSettings


settings = AppSettings()

engine = create_engine(
    settings.database_url.get_secret_value(),
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine)


def get_db():
    with SessionLocal() as session:
        yield session