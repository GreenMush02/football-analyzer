"""Database engine/session helpers.

The pipeline talks to PostgreSQL through SQLAlchemy. Connection details come from
the ``DB_URL`` environment variable (see ``.env.example``), e.g.
``postgresql+psycopg2://tsa:tsa@localhost:5432/tsa``.

Schema DDL/model wiring is fleshed out in Phase 1 (ingestion); this module only
provides the engine/session factory so every other module shares one config path.
"""

from __future__ import annotations

import os
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DB_URL = "postgresql+psycopg2://tsa:tsa@localhost:5432/tsa"


def get_db_url() -> str:
    """Return the SQLAlchemy DB URL from the environment (falling back to the dev default)."""
    return os.environ.get("DB_URL", DEFAULT_DB_URL)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return a process-wide SQLAlchemy engine."""
    return create_engine(get_db_url(), future=True)


def get_sessionmaker() -> sessionmaker[Session]:
    """Return a configured session factory bound to the shared engine."""
    return sessionmaker(bind=get_engine(), future=True, expire_on_commit=False)
