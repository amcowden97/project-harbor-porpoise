"""Provider-neutral contracts for raw live AIS feeds."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum


class ProviderConnectionState(StrEnum):
    """Public connection lifecycle states."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DEGRADED = "degraded"
    STOPPED = "stopped"


@dataclass(frozen=True)
class RawAisMessage:
    """One complete provider record and its receipt time."""

    payload: str
    received_at: datetime


@dataclass
class ProviderHealth:
    """Credential-safe provider telemetry."""

    provider: str
    connection_state: ProviderConnectionState = ProviderConnectionState.DISCONNECTED
    connected_since: datetime | None = None
    last_message_at: datetime | None = None
    messages_received: int = 0
    reconnect_count: int = 0
    last_connection_error: str | None = None


class LiveAisProvider(ABC):
    """Connect to a transport and yield raw AIS records."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider type without connection details."""

    @abstractmethod
    async def messages(self) -> AsyncIterator[RawAisMessage]:
        """Yield raw feed records across reconnects."""
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """Stop the provider and release its transport."""

    @abstractmethod
    def health(self) -> dict[str, object]:
        """Return safe connection telemetry."""


def provider_health_dict(health: ProviderHealth) -> dict[str, object]:
    """Serialize provider health while preserving enum values."""

    result = asdict(health)
    result["connection_state"] = health.connection_state.value
    return result
