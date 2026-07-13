"""SQLAlchemy models for the raw + metric layers (SPEC.md §5).

Phase 0 defines only the declarative base so the package structure is in place.
The concrete table models (teams, players, matches, events, metric_* tables) are
implemented in Phase 1/2 against the frozen schema in SPEC.md §5.
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""
