"""Historical vessel queries and an ingestion-independent replay clock."""

from datetime import UTC, datetime, timedelta
from threading import RLock
from time import monotonic

from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import aliased, sessionmaker

from app.database import VesselObservationRecord, session_factory
from app.models import Vessel

ALLOWED_SPEEDS = (1.0, 2.0, 5.0, 10.0)


class HistoricalVesselRepository:
    """Read immutable observations without touching the live vessel table."""

    def __init__(self, engine: Engine) -> None:
        self._sessions: sessionmaker = session_factory(engine)

    def bounds(self) -> tuple[datetime, datetime] | None:
        with self._sessions() as session:
            start, end = session.execute(
                select(
                    func.min(VesselObservationRecord.observed_at),
                    func.max(VesselObservationRecord.observed_at),
                )
            ).one()
        if start is None or end is None:
            return None
        return (_timestamp(start), _timestamp(end))

    def vessels_at(self, cursor: datetime) -> list[Vessel]:
        """Return each vessel's latest observation at or before the cursor."""

        outer = aliased(VesselObservationRecord)
        inner = aliased(VesselObservationRecord)
        latest = (
            select(inner.id)
            .where(inner.mmsi == outer.mmsi, inner.observed_at <= _stored(cursor))
            .order_by(inner.observed_at.desc(), inner.id.desc())
            .limit(1)
            .correlate(outer)
            .scalar_subquery()
        )
        query = select(outer).where(outer.id == latest).order_by(outer.mmsi)
        with self._sessions() as session:
            rows = session.scalars(query).all()
        return [_to_vessel(row) for row in rows]


class ReplayController:
    """Thread-safe virtual clock over persisted observation timestamps."""

    def __init__(self, repository: HistoricalVesselRepository) -> None:
        self.repository = repository
        self._lock = RLock()
        self._cursor: datetime | None = None
        self._speed = 1.0
        self._paused = True
        self._anchor_real = monotonic()

    def status(self) -> dict[str, object]:
        with self._lock:
            bounds = self.repository.bounds()
            cursor = self._current_cursor(bounds)
            return {
                "available": bounds is not None,
                "start_at": bounds[0] if bounds else None,
                "end_at": bounds[1] if bounds else None,
                "cursor_at": cursor,
                "speed": self._speed,
                "paused": self._paused,
                "allowed_speeds": list(ALLOWED_SPEEDS),
            }

    def configure(
        self,
        *,
        paused: bool | None,
        speed: float | None,
        seek: datetime | None,
    ) -> dict[str, object]:
        with self._lock:
            bounds = self.repository.bounds()
            cursor = self._current_cursor(bounds)
            if speed is not None and speed not in ALLOWED_SPEEDS:
                raise ValueError(f"speed must be one of {ALLOWED_SPEEDS}")
            if seek is not None:
                if seek.utcoffset() is None:
                    raise ValueError("seek timestamp must include a timezone")
                seek = seek.astimezone(UTC)
                if bounds is None or not bounds[0] <= seek <= bounds[1]:
                    raise ValueError("seek timestamp is outside the recorded session")
                cursor = seek
            if speed is not None:
                self._speed = speed
            self._cursor = cursor
            self._anchor_real = monotonic()
            if paused is not None:
                self._paused = paused
            return self.status()

    def vessels(self) -> list[Vessel]:
        status = self.status()
        cursor = status["cursor_at"]
        return [] if cursor is None else self.repository.vessels_at(cursor)

    def _current_cursor(self, bounds: tuple[datetime, datetime] | None) -> datetime | None:
        if bounds is None:
            return None
        cursor = self._cursor or bounds[0]
        if not self._paused:
            cursor += timedelta(seconds=(monotonic() - self._anchor_real) * self._speed)
            if cursor >= bounds[1]:
                cursor = bounds[1]
                self._paused = True
            self._cursor = cursor
            self._anchor_real = monotonic()
        return cursor


def _stored(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _to_vessel(record: VesselObservationRecord) -> Vessel:
    return Vessel(
        mmsi=record.mmsi,
        name=record.name,
        latitude=record.latitude,
        longitude=record.longitude,
        speed_knots=record.speed_knots,
        course_degrees=record.course_degrees,
        vessel_type=record.vessel_type,
        observed_at=record.observed_at,
    )
