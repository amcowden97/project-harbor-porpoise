"""Lifecycle and health management for vessel ingestion."""

import asyncio
import logging
from contextlib import suppress
from dataclasses import asdict, dataclass
from datetime import datetime

from app.config import IngestionSettings
from app.ingestion.base import SourceConfigurationError, VesselSource
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.replay import ReplayVesselSource
from app.ingestion.store import VesselStore

logger = logging.getLogger(__name__)


@dataclass
class IngestionHealth:
    configured_source: str
    status: str = "stopped"
    last_processed_at: datetime | None = None
    tracked_vessels: int = 0
    accepted_observations: int = 0
    rejected_observations: int = 0
    last_error: str | None = None


def create_source(settings: IngestionSettings) -> VesselSource:
    """Build the configured source or fail clearly."""

    if settings.source == "fixture":
        return FixtureVesselSource(settings.resolve_path(settings.fixture_file))
    if settings.source == "replay":
        return ReplayVesselSource(
            settings.resolve_path(settings.replay_file),
            speed=settings.replay_speed,
            loop=settings.replay_loop,
        )
    raise SourceConfigurationError(
        f"unsupported ingestion source {settings.source!r}; expected 'fixture' or 'replay'"
    )


class IngestionManager:
    """Consume one source into latest-vessel state."""

    def __init__(self, source: VesselSource, store: VesselStore) -> None:
        self.source = source
        self.store = store
        self._task: asyncio.Task[None] | None = None
        self._health = IngestionHealth(configured_source=source.name)

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self) -> None:
        """Start one background consumer, ignoring duplicate calls."""

        if self.running:
            return
        logger.info("Starting ingestion source %s", self.source.name)
        self._health.status = "running"
        self._task = asyncio.create_task(self._consume(), name=f"ingestion-{self.source.name}")

    async def stop(self) -> None:
        """Cancel and await the current consumer."""

        if self._task is not None and not self._task.done():
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
        self._task = None
        self._health.status = "stopped"
        logger.info(
            "Stopped ingestion source %s (accepted=%s, rejected=%s)",
            self.source.name,
            self._health.accepted_observations,
            self._health.rejected_observations,
        )

    async def _consume(self) -> None:
        try:
            async for vessel in self.source.stream():
                if self.store.update(vessel):
                    self._health.accepted_observations += 1
                    self._health.last_processed_at = vessel.observed_at
                else:
                    self._health.rejected_observations += 1
                self._health.tracked_vessels = len(self.store.list())
            self._health.rejected_observations += getattr(self.source, "rejected_records", 0)
            self._health.status = "completed"
            logger.info(
                "Ingestion source %s completed (accepted=%s, rejected=%s)",
                self.source.name,
                self._health.accepted_observations,
                self._health.rejected_observations,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._health.status = "failed"
            self._health.last_error = str(exc)
            logger.exception("Ingestion source %s failed", self.source.name)

    def health(self) -> dict[str, object]:
        """Return safe operational state for the health API."""

        self._health.tracked_vessels = len(self.store.list())
        return asdict(self._health)
