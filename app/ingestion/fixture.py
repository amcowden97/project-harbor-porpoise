"""Bundled fixture vessel source."""

import json
from collections.abc import AsyncIterator
from pathlib import Path

from app.ingestion.base import SourceDataError, VesselSource
from app.ingestion.normalization import normalize_vessel
from app.models import Vessel


class FixtureVesselSource(VesselSource):
    """Load deterministic development observations from JSON."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def name(self) -> str:
        return "fixture"

    def load(self) -> list[Vessel]:
        """Read and validate every fixture record."""

        try:
            with self.path.open(encoding="utf-8") as fixture_file:
                records = json.load(fixture_file)
        except FileNotFoundError as exc:
            raise SourceDataError(f"fixture file not found: {self.path}") from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise SourceDataError(f"could not read fixture file {self.path}: {exc}") from exc
        if not isinstance(records, list):
            raise SourceDataError(f"fixture file must contain a JSON array: {self.path}")
        return [normalize_vessel(record, source=self.name) for record in records]

    async def stream(self) -> AsyncIterator[Vessel]:
        for vessel in self.load():
            yield vessel
