"""
Database connection setup.

Uses SQLite for simplicity — the database is just a file at data/jobs.db.
For a real multi-user deployment you'd swap this for PostgreSQL by changing
the DATABASE_URL; everything else stays the same.
"""

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Database file lives in data/ relative to the project root.
# resolve() handles the case where this is run from different working directories.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "jobs.db"
DB_PATH.parent.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{DB_PATH}"

# check_same_thread=False is needed for SQLite + FastAPI's threading model.
# (Not needed for PostgreSQL/MySQL — it's a SQLite quirk.)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


def get_db():
    """
    FastAPI dependency that provides a database session per request.

    Usage in a route:
        @app.get("/things")
        def list_things(db: Session = Depends(get_db)):
            return db.query(Thing).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
