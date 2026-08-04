"""Lifecycle and health management for vessel ingestion."""

import asyncio
import logging
from contextlib import suppress
from dataclasses import asdict, dataclass
from datetime import datetime

from app.config import IngestionSettings
from app.ingestion.base import SourceConfigurationError, VesselSource
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.live import LiveAisSource
from app.ingestion.providers.file import RecordedAisFileProvider
from app.ingestion.providers.tcp import TcpAisProvider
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
    if settings.source == "recorded":
        return LiveAisSource(
            RecordedAisFileProvider(settings.resolve_path(settings.recorded_file)),
            source_name="recorded",
            region=settings.region,
        )
    if settings.source == "replay":
        return ReplayVesselSource(
            settings.resolve_path(settings.replay_file),
            speed=settings.replay_speed,
            loop=settings.replay_loop,
        )
    if settings.source == "live":
        if settings.live.provider != "tcp":
            raise SourceConfigurationError(
                f"unsupported live AIS provider {settings.live.provider!r}; expected 'tcp'"
            )
        return LiveAisSource(
            TcpAisProvider(
                settings.live.host,
                settings.live.port,
                reconnect_seconds=settings.reconnect_seconds,
                max_line_bytes=settings.live.max_line_bytes,
            ),
            region=settings.region,
        )
    raise SourceConfigurationError(
        f"unsupported ingestion source {settings.source!r}; "
        "expected 'fixture', 'recorded', 'replay', or 'live'"
    )


class IngestionManager:
    """Consume one source into latest-vessel state."""

    def __init__(self, source: VesselSource, store: VesselStore) -> None:
        self.source = source
        self.store = store
        self._task: asyncio.Task[None] | None = None
        self._health = IngestionHealth(configured_source=source.name)
        self._positions_accepted = 0
        self._out_of_order_rejections = 0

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

        await self.source.close()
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
                    if getattr(self.source, "last_observation_is_position", False):
                        self._positions_accepted += 1
                else:
                    self._health.rejected_observations += 1
                    if getattr(self.source, "last_observation_is_position", False):
                        self._out_of_order_rejections += 1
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
        details = getattr(self.source, "health", lambda: {})()
        if isinstance(self.source, LiveAisSource):
            details["source"] = self.source.name
            details["positions_accepted"] = self._positions_accepted
            details["last_position_accepted_at"] = self._health.last_processed_at
            details["out_of_order_rejections"] = self._out_of_order_rejections
            details["active_vessel_count"] = self._health.tracked_vessels
            if self._health.last_error is None:
                details["last_error"] = details.get("last_connection_error")
        return {**asdict(self._health), **details}
