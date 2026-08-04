from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine

from app.database import create_schema
from app.ingestion.database_store import DatabaseVesselStore
from app.models import Vessel
from app.replay import HistoricalVesselRepository, ReplayController


def vessel(mmsi: str, timestamp: str, latitude: float) -> Vessel:
    return Vessel(
        mmsi=mmsi,
        name=f"VESSEL {mmsi}",
        latitude=latitude,
        longitude=-122.6,
        speed_knots=10,
        course_degrees=180,
        vessel_type="passenger",
        observed_at=timestamp,
    )


def replay_at(path: Path) -> tuple[DatabaseVesselStore, ReplayController]:
    engine = create_engine(f"sqlite:///{path}")
    create_schema(engine)
    return DatabaseVesselStore(engine), ReplayController(HistoricalVesselRepository(engine))


def test_historical_query_returns_snapshot_without_changing_live_store(tmp_path: Path) -> None:
    store, replay = replay_at(tmp_path / "history.db")
    store.update(vessel("367123456", "2026-07-30T16:00:00Z", 47.1))
    store.update(vessel("367123456", "2026-07-30T16:10:00Z", 47.2))
    store.update(vessel("367234567", "2026-07-30T16:05:00Z", 47.3))

    replay.configure(
        paused=True, speed=None, seek=datetime(2026, 7, 30, 16, 6, tzinfo=UTC)
    )

    assert [(item.mmsi, item.latitude) for item in replay.vessels()] == [
        ("367123456", 47.1),
        ("367234567", 47.3),
    ]
    assert store.list()[0].latitude == 47.2


def test_replay_controls_validate_speed_and_seek(tmp_path: Path) -> None:
    store, replay = replay_at(tmp_path / "controls.db")
    store.update(vessel("367123456", "2026-07-30T16:00:00Z", 47.1))
    store.update(vessel("367123456", "2026-07-30T16:10:00Z", 47.2))

    status = replay.configure(paused=False, speed=5, seek=None)
    assert status["speed"] == 5
    assert status["paused"] is False

    try:
        replay.configure(paused=None, speed=3, seek=None)
    except ValueError as exc:
        assert "speed must be one of" in str(exc)
    else:
        raise AssertionError("unsupported speed was accepted")
