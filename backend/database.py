"""
Database configuration using SQLAlchemy.

The database is chosen entirely by the DATABASE_URL environment variable, so
the same code runs on SQLite locally and on MySQL in a shared environment:

    sqlite:///./crm_hcp.db                                  (default)
    mysql+pymysql://user:password@localhost:3306/crm_hcp

``check_same_thread`` is a SQLite-only connection argument. Passing it
unconditionally, as this module used to, makes any MySQL connection fail.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

load_dotenv()

DEFAULT_DATABASE_URL = "sqlite:///./crm_hcp.db"

DATABASE_URL = os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL


def is_sqlite(url: str) -> bool:
    """Whether a SQLAlchemy URL points at SQLite."""
    return url.startswith("sqlite")


def build_engine_kwargs(url: str) -> dict:
    """Connection settings appropriate to the database behind ``url``."""
    if is_sqlite(url):
        # FastAPI serves requests from a thread pool, and SQLite objects are
        # bound to the thread that created them unless this is relaxed.
        return {"connect_args": {"check_same_thread": False}}

    # MySQL closes idle connections (wait_timeout, 8 hours by default);
    # recycling below that keeps the pool from handing out dead sockets.
    return {"pool_pre_ping": True, "pool_recycle": 3600}


engine = create_engine(DATABASE_URL, **build_engine_kwargs(DATABASE_URL))

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency that provides a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
