import asyncio
from collections.abc import AsyncIterator
from datetime import timedelta

import pytest

from app.config import IngestionSettings
from app.ingestion.base import SourceConfigurationError, VesselSource
from app.ingestion.manager import IngestionManager, create_source
from app.ingestion.store import LatestVesselStore
from app.models import Vessel


def observation(timestamp: str, *, latitude: float = 47.565) -> Vessel:
    return Vessel(
        mmsi="367123456",
        name="TEST",
        latitude=latitude,
        longitude=-122.626,
        speed_knots=1,
        course_degrees=90,
        vessel_type="test",
        observed_at=timestamp,
    )


class BlockingSource(VesselSource):
    def __init__(self, vessel: Vessel) -> None:
        self.vessel = vessel
        self.released = asyncio.Event()

    @property
    def name(self) -> str:
        return "blocking"

    async def stream(self) -> AsyncIterator[Vessel]:
        yield self.vessel
        await self.released.wait()


def test_latest_store_updates_newer_and_rejects_older() -> None:
    store = LatestVesselStore()
    current = observation("2026-07-30T16:00:00Z")
    newer = current.model_copy(
        update={"observed_at": current.observed_at + timedelta(minutes=1), "latitude": 48}
    )
    older = current.model_copy(
        update={"observed_at": current.observed_at - timedelta(minutes=1), "latitude": 46}
    )

    assert store.update(current)
    assert not store.update(older)
    assert store.update(newer)
    assert store.list()[0].latitude == 48
    store.clear()
    assert store.list() == []


def test_manager_start_is_idempotent_and_stop_cancels() -> None:
    async def run() -> None:
        source = BlockingSource(observation("2026-07-30T16:00:00Z"))
        store = LatestVesselStore()
        manager = IngestionManager(source, store)

        await manager.start()
        first_task = manager._task
        await manager.start()
        await asyncio.sleep(0)

        assert manager._task is first_task
        assert manager.running
        assert len(store.list()) == 1
        await manager.stop()
        assert not manager.running
        assert manager.health()["status"] == "stopped"

    asyncio.run(run())


def test_manager_reports_completed_ingestion() -> None:
    async def run() -> dict[str, object]:
        class CompleteSource(VesselSource):
            @property
            def name(self) -> str:
                return "complete"

            async def stream(self) -> AsyncIterator[Vessel]:
                yield observation("2026-07-30T16:00:00Z")

        manager = IngestionManager(CompleteSource(), LatestVesselStore())
        await manager.start()
        assert manager._task is not None
        await manager._task
        return manager.health()

    health = asyncio.run(run())
    assert health["status"] == "completed"
    assert health["accepted_observations"] == 1
    assert health["tracked_vessels"] == 1


def test_unsupported_source_configuration_fails_clearly() -> None:
    with pytest.raises(SourceConfigurationError, match="unsupported ingestion source"):
        create_source(IngestionSettings(source="internet"))
