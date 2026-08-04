"""Compatibility access to bundled fixture vessels."""

from functools import lru_cache

from app.config import PROJECT_ROOT
from app.ingestion.fixture import FixtureVesselSource
from app.models import Vessel

FIXTURE_PATH = PROJECT_ROOT / "data" / "fixtures" / "vessels.json"


@lru_cache
def load_fixture_vessels() -> list[Vessel]:
    """Load fixtures through the same source used by ingestion."""

    return FixtureVesselSource(FIXTURE_PATH).load()
