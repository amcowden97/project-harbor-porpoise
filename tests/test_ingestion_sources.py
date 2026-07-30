import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.ingestion.base import SourceDataError
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.normalization import NormalizationError, normalize_vessel
from app.ingestion.replay import ReplayVesselSource

PUGET_SOUND_BOUNDS = {
    "latitude": (47.53, 47.63),
    "longitude": (-122.70, -122.58),
}


def vessel_record(observed_at: str, **overrides: object) -> dict[str, object]:
    record: dict[str, object] = {
        "mmsi": 367123456,
        "name": "  TEST VESSEL ",
        "lat": "47.565",
        "lon": "-122.626",
        "sog": "4.5",
        "cog": "90",
        "heading": 91,
        "vessel_type": " Cargo ",
        "timestamp": observed_at,
    }
    record.update(overrides)
    return record


def write_replay(path: Path, records: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")


def collect(source: FixtureVesselSource | ReplayVesselSource, count: int | None = None):
    async def run():
        observations = []
        async for observation in source.stream():
            observations.append(observation)
            if count is not None and len(observations) == count:
                break
        return observations

    return asyncio.run(run())


def test_fixture_source_loads_existing_five_vessels() -> None:
    source = FixtureVesselSource(Path("data/fixtures/vessels.json"))

    vessels = collect(source)

    assert source.name == "fixture"
    assert len(vessels) == 5


def test_fixture_coordinates_stay_within_puget_sound_bounds() -> None:
    vessels = collect(FixtureVesselSource(Path("data/fixtures/vessels.json")))

    assert all(
        PUGET_SOUND_BOUNDS["latitude"][0]
        <= vessel.latitude
        <= PUGET_SOUND_BOUNDS["latitude"][1]
        and PUGET_SOUND_BOUNDS["longitude"][0]
        <= vessel.longitude
        <= PUGET_SOUND_BOUNDS["longitude"][1]
        for vessel in vessels
    )


def test_replay_coordinates_stay_within_puget_sound_bounds() -> None:
    vessels = collect(ReplayVesselSource(Path("data/fixtures/ais_replay.jsonl"), immediate=True))

    assert all(
        PUGET_SOUND_BOUNDS["latitude"][0]
        <= vessel.latitude
        <= PUGET_SOUND_BOUNDS["latitude"][1]
        and PUGET_SOUND_BOUNDS["longitude"][0]
        <= vessel.longitude
        <= PUGET_SOUND_BOUNDS["longitude"][1]
        for vessel in vessels
    )


def test_fixture_source_reports_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SourceDataError, match="fixture file not found"):
        FixtureVesselSource(tmp_path / "missing.json").load()


def test_fixture_source_reports_malformed_data(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{bad json", encoding="utf-8")

    with pytest.raises(SourceDataError, match="could not read fixture"):
        FixtureVesselSource(path).load()


def test_normalization_canonicalizes_source_values() -> None:
    vessel = normalize_vessel(vessel_record("2026-07-30T16:00:00-07:00"), source="test")

    assert vessel.mmsi == "367123456"
    assert vessel.name == "TEST VESSEL"
    assert vessel.latitude == 47.565
    assert vessel.speed_knots == 4.5
    assert vessel.vessel_type == "cargo"
    assert vessel.observed_at == datetime(2026, 7, 30, 23, tzinfo=UTC)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"mmsi": "123"}, "invalid test vessel"),
        ({"lat": 91}, "invalid test vessel"),
        ({"lon": -181}, "invalid test vessel"),
        ({"sog": -1}, "invalid test vessel"),
        ({"cog": 360}, "invalid test vessel"),
        ({"heading": 400}, "heading must be"),
        ({"timestamp": None}, "timestamp is required"),
        ({"timestamp": "not-a-date"}, "invalid observation timestamp"),
        ({"timestamp": "2026-07-30T16:00:00"}, "must include a timezone"),
    ],
)
def test_normalization_rejects_invalid_records(
    overrides: dict[str, object], message: str
) -> None:
    with pytest.raises(NormalizationError, match=message):
        normalize_vessel(
            vessel_record("2026-07-30T16:00:00Z", **overrides),
            source="test",
        )


def test_replay_orders_observations_and_immediate_mode_does_not_sleep(tmp_path: Path) -> None:
    path = tmp_path / "replay.jsonl"
    write_replay(
        path,
        [
            vessel_record("2026-07-30T16:01:00Z"),
            vessel_record("2026-07-30T16:00:00Z"),
        ],
    )

    async def fail_sleep(_: float) -> None:
        raise AssertionError("immediate playback must not sleep")

    observations = collect(ReplayVesselSource(path, immediate=True, sleep=fail_sleep))

    assert [item.observed_at.minute for item in observations] == [0, 1]


def test_replay_scales_delays_without_real_sleep(tmp_path: Path) -> None:
    path = tmp_path / "replay.jsonl"
    write_replay(
        path,
        [
            vessel_record("2026-07-30T16:00:00Z"),
            vessel_record("2026-07-30T16:01:00Z"),
        ],
    )
    delays: list[float] = []

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    collect(ReplayVesselSource(path, speed=2, sleep=record_sleep))

    assert delays == [30]


def test_replay_loop_restarts_predictably(tmp_path: Path) -> None:
    path = tmp_path / "replay.jsonl"
    write_replay(path, [vessel_record("2026-07-30T16:00:00Z")])

    observations = collect(ReplayVesselSource(path, loop=True, immediate=True), count=3)

    assert len(observations) == 3


def test_replay_rejects_bad_line_and_continues(tmp_path: Path) -> None:
    path = tmp_path / "replay.jsonl"
    path.write_text(
        "{bad}\n" + json.dumps(vessel_record("2026-07-30T16:00:00Z")),
        encoding="utf-8",
    )
    source = ReplayVesselSource(path, immediate=True)

    assert len(collect(source)) == 1
    assert source.rejected_records == 1
