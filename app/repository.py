"""Local data access used until persistent ingestion is introduced."""

import json
from functools import lru_cache
from pathlib import Path

from app.config import PROJECT_ROOT
from app.models import Vessel

FIXTURE_PATH = PROJECT_ROOT / "data" / "fixtures" / "vessels.json"


@lru_cache
def load_fixture_vessels() -> list[Vessel]:
    """Load and validate the bundled development vessels."""

    with FIXTURE_PATH.open(encoding="utf-8") as fixture_file:
        records = json.load(fixture_file)
    return [Vessel.model_validate(record) for record in records]

