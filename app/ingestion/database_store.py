"""Persistent latest-vessel storage backed by SQLAlchemy."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database import VesselObservationRecord, VesselRecord, create_schema, session_factory
from app.models import Vessel


class DatabaseVesselStore:
    """Persist only the newest canonical observation for each MMSI."""

    def __init__(
        self,
        engine: Engine,
        *,
        expiry_seconds: float | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        create_schema(engine)
        self._sessions: sessionmaker = session_factory(engine)
        self._expiry = (
            timedelta(seconds=expiry_seconds) if expiry_seconds is not None else None
        )
        self._clock = clock

    def update(self, vessel: Vessel) -> bool:
        """Atomically insert or replace a newer observation."""

        observed_at = vessel.observed_at.astimezone(UTC).isoformat()
        with self._sessions.begin() as session:
            current = session.get(VesselRecord, vessel.mmsi)
            if current is not None and not self._should_update(current, vessel, observed_at):
                return False
            values = vessel.model_dump(exclude={"observed_at"})
            session.add(VesselObservationRecord(**values, observed_at=observed_at))
            if current is None:
                session.add(
                    VesselRecord(
                        **values,
                        observed_at=observed_at,
                        updated_at=self._clock(),
                    )
                )
            else:
                for key, value in values.items():
                    setattr(current, key, value)
                current.observed_at = observed_at
                current.updated_at = self._clock()
        return True

    @staticmethod
    def _should_update(current: VesselRecord, vessel: Vessel, observed_at: str) -> bool:
        if observed_at < current.observed_at:
            return False
        current_vessel = DatabaseVesselStore._to_vessel(current)
        if vessel == current_vessel:
            return False
        if observed_at == current.observed_at:
            same_position = all(
                (
                    vessel.latitude == current.latitude,
                    vessel.longitude == current.longitude,
                    vessel.speed_knots == current.speed_knots,
                    vessel.course_degrees == current.course_degrees,
                )
            )
            return same_position
        return True

    def list(self) -> list[Vessel]:
        """Return current observations in stable MMSI order."""

        with self._sessions() as session:
            query = select(VesselRecord)
            if self._expiry is not None:
                query = query.where(VesselRecord.updated_at >= self._clock() - self._expiry)
            rows = session.scalars(query.order_by(VesselRecord.mmsi)).all()
            return [self._to_vessel(row) for row in rows]

    def clear(self) -> None:
        with self._sessions.begin() as session:
            session.execute(delete(VesselRecord))

    def healthy(self) -> bool:
        """Verify that the database accepts a simple query."""

        with self._sessions() as session:
            session.execute(text("SELECT 1"))
        return True

    @staticmethod
    def _to_vessel(record: VesselRecord) -> Vessel:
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
