import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest

from app.config import RegionSettings, get_settings
from app.ingestion.ais import AisDecodeError, AisPosition, NmeaAisDecoder
from app.ingestion.live import LiveAisSource
from app.ingestion.manager import IngestionManager
from app.ingestion.providers.base import (
    LiveAisProvider,
    ProviderConnectionState,
    RawAisMessage,
)
from app.ingestion.providers.tcp import TcpAisProvider
from app.ingestion.store import LatestVesselStore


def _set_unsigned(bits: list[str], start: int, length: int, value: int) -> None:
    bits[start : start + length] = f"{value:0{length}b}"


def _set_signed(bits: list[str], start: int, length: int, value: int) -> None:
    _set_unsigned(bits, start, length, value % (1 << length))


def _set_text(bits: list[str], start: int, length: int, value: str) -> None:
    alphabet = "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_ !\"#$%&'()*+,-./0123456789:;<=>?"
    padded = value.upper().ljust(length // 6, "@")
    for offset, character in enumerate(padded[: length // 6]):
        _set_unsigned(bits, start + offset * 6, 6, alphabet.index(character))


def _payload(bits: list[str]) -> tuple[str, int]:
    fill = (-len(bits)) % 6
    padded = "".join(bits) + ("0" * fill)
    characters = []
    for offset in range(0, len(padded), 6):
        value = int(padded[offset : offset + 6], 2)
        characters.append(chr(value + (48 if value < 40 else 56)))
    return "".join(characters), fill


def _sentence(payload: str, fill: int, *, total: int = 1, number: int = 1, sequence: str = ""):
    body = f"AIVDM,{total},{number},{sequence},A,{payload},{fill}"
    checksum = 0
    for character in body:
        checksum ^= ord(character)
    return f"!{body}*{checksum:02X}"


def position_sentence(
    message_type: int = 1,
    *,
    mmsi: int = 367123456,
    latitude: float = 47.565,
    longitude: float = -122.626,
    speed: float = 12.4,
    course: float = 180,
    second: int = 0,
) -> str:
    bits = ["0"] * 168
    _set_unsigned(bits, 0, 6, message_type)
    _set_unsigned(bits, 8, 30, mmsi)
    if message_type in {1, 2, 3}:
        _set_unsigned(bits, 38, 4, 0)
        _set_unsigned(bits, 50, 10, round(speed * 10))
        _set_signed(bits, 61, 28, round(longitude * 600_000))
        _set_signed(bits, 89, 27, round(latitude * 600_000))
        _set_unsigned(bits, 116, 12, round(course * 10))
        _set_unsigned(bits, 128, 9, round(course) % 360)
        _set_unsigned(bits, 137, 6, second)
    else:
        _set_unsigned(bits, 46, 10, round(speed * 10))
        _set_signed(bits, 57, 28, round(longitude * 600_000))
        _set_signed(bits, 85, 27, round(latitude * 600_000))
        _set_unsigned(bits, 112, 12, round(course * 10))
        _set_unsigned(bits, 124, 9, round(course) % 360)
        _set_unsigned(bits, 133, 6, second)
    payload, fill = _payload(bits)
    return _sentence(payload, fill)


def static_type_24_sentence(
    *,
    mmsi: int = 367123456,
    name: str = "SALISH TEST",
) -> str:
    bits = ["0"] * 160
    _set_unsigned(bits, 0, 6, 24)
    _set_unsigned(bits, 8, 30, mmsi)
    _set_unsigned(bits, 38, 2, 0)
    _set_text(bits, 40, 120, name)
    payload, fill = _payload(bits)
    return _sentence(payload, fill)


def static_type_5_sentences(
    *,
    mmsi: int = 367123456,
    name: str = "SALISH TEST",
) -> list[str]:
    bits = ["0"] * 424
    _set_unsigned(bits, 0, 6, 5)
    _set_unsigned(bits, 8, 30, mmsi)
    _set_text(bits, 70, 42, "WDF1234")
    _set_text(bits, 112, 120, name)
    _set_unsigned(bits, 232, 8, 70)
    _set_text(bits, 302, 120, "BREMERTON")
    payload, fill = _payload(bits)
    midpoint = 36
    return [
        _sentence(payload[:midpoint], 0, total=2, number=1, sequence="7"),
        _sentence(payload[midpoint:], fill, total=2, number=2, sequence="7"),
    ]


class FakeProvider(LiveAisProvider):
    def __init__(self, messages: list[RawAisMessage]) -> None:
        self.records = messages
        self.closed = False

    @property
    def name(self) -> str:
        return "fake"

    async def messages(self) -> AsyncIterator[RawAisMessage]:
        for message in self.records:
            yield message

    async def close(self) -> None:
        self.closed = True

    def health(self) -> dict[str, object]:
        return {
            "provider": self.name,
            "connection_state": "connected",
            "messages_received": len(self.records),
            "reconnect_count": 0,
            "connected_since": None,
            "last_message_at": self.records[-1].received_at if self.records else None,
            "last_connection_error": None,
        }


def collect(source: LiveAisSource):
    async def run():
        return [item async for item in source.stream()]

    return asyncio.run(run())


@pytest.mark.parametrize("message_type", [1, 2, 3, 18])
def test_decodes_core_position_reports(message_type: int) -> None:
    decoded = NmeaAisDecoder().decode(position_sentence(message_type))

    assert isinstance(decoded, AisPosition)
    assert decoded.message_type == message_type
    assert decoded.mmsi == "367123456"
    assert decoded.latitude == pytest.approx(47.565)
    assert decoded.longitude == pytest.approx(-122.626)
    assert decoded.speed_knots == 12.4
    assert decoded.course_degrees == 180
    assert decoded.utc_second == 0
    if message_type == 18:
        assert decoded.navigation_status is None


def test_decoder_rejects_malformed_and_unavailable_coordinates() -> None:
    with pytest.raises(AisDecodeError, match="checksum"):
        NmeaAisDecoder().decode(position_sentence()[:-2] + "00")

    unavailable = position_sentence(latitude=91)
    with pytest.raises(AisDecodeError, match="not available"):
        NmeaAisDecoder().decode(unavailable)


def test_decoder_rejects_invalid_mmsi() -> None:
    with pytest.raises(AisDecodeError, match="MMSI"):
        NmeaAisDecoder().decode(position_sentence(mmsi=123))


def test_decoder_assembles_multipart_type_5_static_data() -> None:
    decoder = NmeaAisDecoder()
    first, second = static_type_5_sentences()

    assert decoder.decode(first) is None
    decoded = decoder.decode(second)
    assert decoded is not None
    assert decoded.message_type == 5
    assert decoded.name == "SALISH TEST"
    assert decoded.callsign == "WDF1234"
    assert decoded.destination == "BREMERTON"
    assert decoded.vessel_type_code == 70


def test_live_source_uses_mmsi_name_until_static_metadata_arrives() -> None:
    now = datetime(2026, 7, 30, 16, tzinfo=UTC)
    provider = FakeProvider(
        [
            RawAisMessage(position_sentence(), now),
            RawAisMessage(static_type_24_sentence(name="SALISH TEST"), now + timedelta(seconds=1)),
        ]
    )

    vessels = collect(LiveAisSource(provider))

    assert vessels[0].name == "MMSI 367123456"
    assert vessels[1].name == "SALISH TEST"
    assert vessels[1].latitude == vessels[0].latitude
    assert vessels[1].observed_at == vessels[0].observed_at


def test_live_source_counts_malformed_and_region_filtered_messages() -> None:
    now = datetime(2026, 7, 30, 16, tzinfo=UTC)
    provider = FakeProvider(
        [
            RawAisMessage("not nmea", now),
            RawAisMessage(position_sentence(latitude=45, longitude=-122), now),
            RawAisMessage(position_sentence(latitude=47.6, longitude=-122.6), now),
        ]
    )
    region = RegionSettings(
        enabled=True,
        min_latitude=47,
        max_latitude=49,
        min_longitude=-124,
        max_longitude=-121,
    )
    source = LiveAisSource(provider, region=region)

    assert len(collect(source)) == 1
    assert source.health()["malformed_messages"] == 1
    assert source.health()["region_rejections"] == 1


def test_disabled_region_accepts_valid_outside_position() -> None:
    now = datetime(2026, 7, 30, 16, tzinfo=UTC)
    provider = FakeProvider([RawAisMessage(position_sentence(latitude=45), now)])

    assert len(collect(LiveAisSource(provider, region=RegionSettings(enabled=False)))) == 1


def test_live_environment_overrides_are_typed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HARBOR_PORPOISE_INGESTION_SOURCE", "live")
    monkeypatch.setenv("HARBOR_PORPOISE_LIVE_PORT", "12000")
    monkeypatch.setenv("HARBOR_PORPOISE_REGION_ENABLED", "true")
    monkeypatch.setenv("HARBOR_PORPOISE_RECONNECT_SECONDS", "2.5")
    get_settings.cache_clear()
    try:
        settings = get_settings().ingestion
        assert settings.source == "live"
        assert settings.live.port == 12000
        assert settings.region.enabled
        assert settings.reconnect_seconds == 2.5
    finally:
        get_settings.cache_clear()


def test_store_expiry_and_equal_timestamp_ordering_are_deterministic() -> None:
    now = datetime(2026, 7, 30, 16, tzinfo=UTC)
    current_time = [now]
    first = collect(
        LiveAisSource(FakeProvider([RawAisMessage(position_sentence(), now)]))
    )[0]
    duplicate = first.model_copy()
    conflicting = first.model_copy(update={"latitude": 48})
    enriched = first.model_copy(update={"name": "ENRICHED"})
    older = first.model_copy(update={"observed_at": now - timedelta(seconds=1)})
    store = LatestVesselStore(
        expiry_seconds=60,
        clock=lambda: current_time[0],
    )

    assert store.update(first)
    assert not store.update(duplicate)
    assert not store.update(conflicting)
    assert store.update(enriched)
    assert not store.update(older)
    current_time[0] += timedelta(seconds=61)
    assert store.list() == []
    current_time[0] = now
    assert store.list()[0].name == "ENRICHED"


def test_manager_reports_live_health_and_closes_provider() -> None:
    async def run() -> tuple[dict[str, object], bool]:
        now = datetime(2026, 7, 30, 16, tzinfo=UTC)
        provider = FakeProvider(
            [
                RawAisMessage(position_sentence(), now),
                RawAisMessage(position_sentence(), now),
                RawAisMessage("bad", now),
            ]
        )
        manager = IngestionManager(LiveAisSource(provider), LatestVesselStore())
        await manager.start()
        assert manager._task is not None
        await manager._task
        health = manager.health()
        await manager.stop()
        return health, provider.closed

    health, closed = asyncio.run(run())
    assert health["positions_accepted"] == 1
    assert health["out_of_order_rejections"] == 1
    assert health["malformed_messages"] == 1
    assert health["active_vessel_count"] == 1
    assert closed


def test_tcp_report_utc_seconds_reject_delayed_position() -> None:
    async def run() -> dict[str, object]:
        now = datetime(2026, 7, 30, 16, 0, 3, tzinfo=UTC)
        provider = FakeProvider(
            [
                RawAisMessage(position_sentence(latitude=47.6, second=2), now),
                RawAisMessage(
                    position_sentence(latitude=47.5, second=1),
                    now + timedelta(seconds=1),
                ),
            ]
        )
        manager = IngestionManager(LiveAisSource(provider), LatestVesselStore())
        await manager.start()
        assert manager._task is not None
        await manager._task
        return manager.health()

    health = asyncio.run(run())
    assert health["positions_accepted"] == 1
    assert health["out_of_order_rejections"] == 1


def test_tcp_provider_disconnects_reconnects_and_shuts_down() -> None:
    async def run() -> tuple[list[str], dict[str, object]]:
        calls = 0
        sleeps: list[float] = []

        class Writer:
            def close(self) -> None:
                pass

            async def wait_closed(self) -> None:
                pass

        async def open_connection(*_: object):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise ConnectionRefusedError("offline")
            reader = asyncio.StreamReader()
            reader.feed_data((position_sentence() + "\n").encode())
            reader.feed_eof()
            return reader, Writer()

        async def sleep(delay: float) -> None:
            sleeps.append(delay)

        provider = TcpAisProvider(
            "127.0.0.1",
            10110,
            reconnect_seconds=3,
            sleep=sleep,
            open_connection=open_connection,
        )
        payloads: list[str] = []
        async for record in provider.messages():
            payloads.append(record.payload)
            await provider.close()
        return payloads, provider.health()

    payloads, health = asyncio.run(run())
    assert len(payloads) == 1
    assert health["connection_state"] == ProviderConnectionState.STOPPED.value
    assert health["messages_received"] == 1
    assert health["reconnect_count"] == 1
