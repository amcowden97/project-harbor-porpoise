from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine

from app.ingestion.database_store import DatabaseVesselStore
from app.models import Vessel


def observation(timestamp: str, *, latitude: float = 47.565) -> Vessel:
    return Vessel(
        mmsi="367123456",
        name="DATABASE TEST",
        latitude=latitude,
        longitude=-122.626,
        speed_knots=12.4,
        course_degrees=180,
        vessel_type="passenger",
        observed_at=timestamp,
    )


def store_at(path: Path) -> DatabaseVesselStore:
    return DatabaseVesselStore(create_engine(f"sqlite:///{path}"))


def test_database_store_persists_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "vessels.db"
    first = store_at(path)

    assert first.update(observation("2026-07-30T16:00:00Z"))

    reopened = store_at(path)
    assert reopened.healthy()
    assert reopened.list() == [observation("2026-07-30T16:00:00Z")]


def test_database_store_rejects_stale_observations(tmp_path: Path) -> None:
    store = store_at(tmp_path / "vessels.db")

    assert store.update(observation("2026-07-30T16:01:00Z", latitude=48))
    assert not store.update(observation("2026-07-30T16:00:00Z", latitude=46))
    assert store.list()[0].latitude == 48


def test_database_store_expires_live_state_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "vessels.db"
    now = datetime(2026, 8, 4, 20, tzinfo=UTC)
    first = DatabaseVesselStore(
        create_engine(f"sqlite:///{path}"), expiry_seconds=60, clock=lambda: now
    )
    assert first.update(observation("2026-08-04T20:00:00Z"))

    reopened = DatabaseVesselStore(
        create_engine(f"sqlite:///{path}"),
        expiry_seconds=60,
        clock=lambda: now + timedelta(seconds=61),
    )
    assert reopened.list() == []

