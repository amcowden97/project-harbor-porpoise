"""Timestamp-driven AIS replay source."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

from app.ingestion.base import SourceDataError, VesselSource
from app.ingestion.normalization import NormalizationError, normalize_vessel
from app.models import Vessel

logger = logging.getLogger(__name__)
Sleep = Callable[[float], Awaitable[None]]


class ReplayVesselSource(VesselSource):
    """Replay JSON Lines observations in timestamp order."""

    def __init__(
        self,
        path: Path,
        *,
        speed: float = 1.0,
        loop: bool = False,
        immediate: bool = False,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        if speed <= 0:
            raise ValueError("replay speed must be greater than zero")
        self.path = path
        self.speed = speed
        self.loop = loop
        self.immediate = immediate
        self._sleep = sleep
        self.rejected_records = 0

    @property
    def name(self) -> str:
        return "replay"

    def load(self) -> list[Vessel]:
        """Parse valid records, rejecting bad lines without losing the replay."""

        observations: list[Vessel] = []
        self.rejected_records = 0
        try:
            replay_file = self.path.open(encoding="utf-8")
        except (FileNotFoundError, OSError) as exc:
            raise SourceDataError(f"could not open replay file {self.path}: {exc}") from exc
        with replay_file:
            for line_number, line in enumerate(replay_file, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    observations.append(normalize_vessel(record, source=self.name))
                except (json.JSONDecodeError, NormalizationError, TypeError) as exc:
                    self.rejected_records += 1
                    logger.warning("Rejected replay record on line %s: %s", line_number, exc)
        observations.sort(key=lambda vessel: vessel.observed_at)
        return observations

    async def stream(self) -> AsyncIterator[Vessel]:
        observations = self.load()
        if not observations:
            logger.info("Replay file contains no valid observations")
            return
        logger.info("Starting replay from %s", self.path)
        while True:
            previous = None
            for observation in observations:
                if previous is not None and not self.immediate:
                    delay = (observation.observed_at - previous).total_seconds() / self.speed
                    if delay > 0:
                        await self._sleep(delay)
                yield observation
                previous = observation.observed_at
            if not self.loop:
                logger.info("Replay completed")
                return
