"""Source-independent vessel ingestion."""

from app.ingestion.base import IngestionError, VesselSource
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.manager import IngestionManager, create_source
from app.ingestion.replay import ReplayVesselSource
from app.ingestion.store import LatestVesselStore

__all__ = [
    "FixtureVesselSource",
    "IngestionError",
    "IngestionManager",
    "LatestVesselStore",
    "ReplayVesselSource",
    "VesselSource",
    "create_source",
]
