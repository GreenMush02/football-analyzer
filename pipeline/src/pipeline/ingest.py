"""StatsBomb open-data ingestion (SPEC.md §4, Phase 1).

Downloads competitions/matches/events via ``statsbombpy`` and loads them into the
raw Postgres schema. Implemented in Phase 1; Phase 0 provides the module stub.
"""

from __future__ import annotations
