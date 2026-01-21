from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from prism_aew.core.config import settings


# SQLAlchemy engine (sync, simple, robust)
engine = create_engine(
    settings.postgres_dsn,
    pool_pre_ping=True,
)


# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_session() -> Session:
    """
    Returns a SQLAlchemy session.
    Caller is responsible for commit / rollback.
    """
    return SessionLocal()
