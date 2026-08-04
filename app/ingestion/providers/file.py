"""One-pass provider for timestamped recorded NMEA AIS files."""

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

from app.ingestion.base import SourceDataError
from app.ingestion.providers.base import LiveAisProvider, RawAisMessage


class RecordedAisFileProvider(LiveAisProvider):
    """Read JSON Lines AIS captures without replay timing or looping."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._messages_received = 0
        self._rejected_messages = 0
        self._last_message_at: datetime | None = None

    @property
    def name(self) -> str:
        return "recorded-file"

    async def messages(self) -> AsyncIterator[RawAisMessage]:
        try:
            capture = self.path.open(encoding="utf-8")
        except OSError as exc:
            raise SourceDataError(f"could not open recorded AIS file {self.path}: {exc}") from exc
        with capture:
            for line in capture:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    received_at = datetime.fromisoformat(
                        str(record["received_at"]).replace("Z", "+00:00")
                    )
                    if received_at.tzinfo is None:
                        raise ValueError("received_at must include a timezone")
                    payload = str(record["payload"]).strip()
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    self._rejected_messages += 1
                    continue
                self._messages_received += 1
                self._last_message_at = received_at.astimezone(UTC)
                yield RawAisMessage(payload=payload, received_at=self._last_message_at)

    async def close(self) -> None:
        return None

    def health(self) -> dict[str, object]:
        return {
            "provider": self.name,
            "connection_state": "completed",
            "connected_since": None,
            "last_message_at": self._last_message_at,
            "messages_received": self._messages_received,
            "reconnect_count": 0,
            "last_connection_error": None,
            "provider_rejected_messages": self._rejected_messages,
        }

