"""Reconnectable newline-delimited TCP AIS provider."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import suppress
from datetime import UTC, datetime

from app.ingestion.providers.base import (
    LiveAisProvider,
    ProviderConnectionState,
    ProviderHealth,
    RawAisMessage,
    provider_health_dict,
)

Clock = Callable[[], datetime]
Sleep = Callable[[float], Awaitable[None]]
OpenConnection = Callable[..., Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]]


class TcpAisProvider(LiveAisProvider):
    """Receive newline-delimited NMEA AIS sentences from a TCP server."""

    def __init__(
        self,
        host: str,
        port: int,
        *,
        reconnect_seconds: float = 10,
        max_line_bytes: int = 1024,
        clock: Clock = lambda: datetime.now(UTC),
        sleep: Sleep = asyncio.sleep,
        open_connection: OpenConnection = asyncio.open_connection,
    ) -> None:
        self.host = host
        self.port = port
        self.reconnect_seconds = reconnect_seconds
        self.max_line_bytes = max_line_bytes
        self._clock = clock
        self._sleep = sleep
        self._open_connection = open_connection
        self._writer: asyncio.StreamWriter | None = None
        self._closed = False
        self._health = ProviderHealth(provider=self.name)
        self._rejected_records = 0

    @property
    def name(self) -> str:
        return "tcp"

    async def messages(self) -> AsyncIterator[RawAisMessage]:
        connection_attempts = 0
        while not self._closed:
            if connection_attempts:
                self._health.reconnect_count += 1
            connection_attempts += 1
            self._health.connection_state = ProviderConnectionState.CONNECTING
            try:
                reader, self._writer = await self._open_connection(self.host, self.port)
                self._health.connection_state = ProviderConnectionState.CONNECTED
                self._health.connected_since = self._clock()
                self._health.last_connection_error = None
                while not self._closed:
                    try:
                        line = await reader.readline()
                    except ValueError:
                        self._health.last_connection_error = "oversized AIS feed record"
                        self._rejected_records += 1
                        await reader.read(self.max_line_bytes)
                        continue
                    if not line:
                        raise ConnectionError("AIS TCP feed closed")
                    if len(line) > self.max_line_bytes:
                        self._health.last_connection_error = "oversized AIS feed record"
                        self._rejected_records += 1
                        continue
                    payload = line.decode("ascii", errors="replace").strip()
                    if not payload:
                        continue
                    received_at = self._clock()
                    self._health.messages_received += 1
                    self._health.last_message_at = received_at
                    yield RawAisMessage(payload=payload, received_at=received_at)
            except asyncio.CancelledError:
                raise
            except (OSError, ConnectionError, UnicodeError) as exc:
                self._health.connection_state = ProviderConnectionState.DEGRADED
                self._health.last_connection_error = str(exc)
                await self._close_writer()
                if not self._closed:
                    await self._sleep(self.reconnect_seconds)
            finally:
                await self._close_writer()
        self._health.connection_state = ProviderConnectionState.STOPPED

    async def _close_writer(self) -> None:
        if self._writer is not None:
            self._writer.close()
            with suppress(Exception):
                await self._writer.wait_closed()
            self._writer = None

    async def close(self) -> None:
        self._closed = True
        await self._close_writer()
        self._health.connection_state = ProviderConnectionState.STOPPED

    def health(self) -> dict[str, object]:
        return {
            **provider_health_dict(self._health),
            "provider_rejected_messages": self._rejected_records,
        }
