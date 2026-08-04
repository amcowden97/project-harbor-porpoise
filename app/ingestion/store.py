"""In-memory latest vessel state."""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from threading import RLock
from typing import Protocol

from app.models import Vessel


class VesselStore(Protocol):
    """Replaceable storage boundary for latest observations."""

    def update(self, vessel: Vessel) -> bool: ...

    def list(self) -> list[Vessel]: ...

    def clear(self) -> None: ...


class LatestVesselStore:
    """Retain only the newest observation for each MMSI."""

    def __init__(
        self,
        vessels: Iterable[Vessel] = (),
        *,
        expiry_seconds: float | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._vessels: dict[str, Vessel] = {}
        self._accepted_at: dict[str, datetime] = {}
        self._lock = RLock()
        self._expiry = (
            timedelta(seconds=expiry_seconds) if expiry_seconds is not None else None
        )
        self._clock = clock
        for vessel in vessels:
            self.update(vessel)

    def update(self, vessel: Vessel) -> bool:
        """Store newer data or metadata enrichment; reject stale/duplicate data."""

        with self._lock:
            current = self._vessels.get(vessel.mmsi)
            if current is not None:
                if vessel.observed_at < current.observed_at or vessel == current:
                    return False
                if vessel.observed_at == current.observed_at:
                    same_position = (
                        vessel.latitude == current.latitude
                        and vessel.longitude == current.longitude
                        and vessel.speed_knots == current.speed_knots
                        and vessel.course_degrees == current.course_degrees
                    )
                    if not same_position:
                        return False
            self._vessels[vessel.mmsi] = vessel
            self._accepted_at[vessel.mmsi] = self._clock()
            return True

    def list(self) -> list[Vessel]:
        """Return current vessels in stable MMSI order."""

        with self._lock:
            if self._expiry is not None:
                cutoff = self._clock() - self._expiry
                return [
                    self._vessels[mmsi]
                    for mmsi in sorted(self._vessels)
                    if self._accepted_at[mmsi] >= cutoff
                ]
            return [self._vessels[mmsi] for mmsi in sorted(self._vessels)]

    def clear(self) -> None:
        with self._lock:
            self._vessels.clear()
            self._accepted_at.clear()
