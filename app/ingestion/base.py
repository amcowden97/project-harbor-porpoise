"""Contracts and errors shared by vessel sources."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from app.models import Vessel


class IngestionError(Exception):
    """Base class for expected ingestion failures."""


class SourceConfigurationError(IngestionError):
    """Raised when an ingestion source cannot be configured."""


class SourceDataError(IngestionError):
    """Raised when source data cannot be loaded or parsed."""


class VesselSource(ABC):
    """An asynchronous provider of canonical vessel observations."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return a stable identifier for health and logging."""

    @abstractmethod
    async def stream(self) -> AsyncIterator[Vessel]:
        """Yield normalized vessel observations."""
        raise NotImplementedError

    async def close(self) -> None:
        """Release source resources during application shutdown."""

        return None
