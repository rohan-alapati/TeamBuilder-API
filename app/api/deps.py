from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.db import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Scopes one SQLAlchemy session to exactly one request's lifetime.

    FastAPI runs everything before `yield` on request start and everything
    after it during teardown - guaranteed to run (even on an exception in the
    endpoint), so the session is always closed rather than leaked per request.
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
