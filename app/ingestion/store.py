"""In-memory latest vessel state."""

from collections.abc import Iterable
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

    def __init__(self, vessels: Iterable[Vessel] = ()) -> None:
        self._vessels: dict[str, Vessel] = {}
        self._lock = RLock()
        for vessel in vessels:
            self.update(vessel)

    def update(self, vessel: Vessel) -> bool:
        """Store an observation unless it is older than current state."""

        with self._lock:
            current = self._vessels.get(vessel.mmsi)
            if current is not None and vessel.observed_at < current.observed_at:
                return False
            self._vessels[vessel.mmsi] = vessel
            return True

    def list(self) -> list[Vessel]:
        """Return current vessels in stable MMSI order."""

        with self._lock:
            return [self._vessels[mmsi] for mmsi in sorted(self._vessels)]

    def clear(self) -> None:
        with self._lock:
            self._vessels.clear()
