import asyncio
import json
from pathlib import Path

from app.config import IngestionSettings
from app.ingestion.live import LiveAisSource
from app.ingestion.manager import create_source
from app.ingestion.providers.file import RecordedAisFileProvider


def collect(provider: RecordedAisFileProvider):
    async def run():
        return [message async for message in provider.messages()]

    return asyncio.run(run())


async def collect_vessels(source: LiveAisSource):
    return [vessel async for vessel in source.stream()]


def test_recorded_provider_reads_once_and_rejects_bad_lines(tmp_path: Path) -> None:
    path = tmp_path / "capture.jsonl"
    valid = {
        "received_at": "2026-07-30T16:00:00Z",
        "payload": "!AIVDM,1,1,,A,15N7L0001tG>bJPK=pN725`00000,0*4B",
    }
    path.write_text("bad json\n" + json.dumps(valid) + "\n", encoding="utf-8")
    provider = RecordedAisFileProvider(path)

    messages = collect(provider)

    assert len(messages) == 1
    assert messages[0].payload == valid["payload"]
    assert provider.health()["provider_rejected_messages"] == 1


def test_recorded_source_uses_existing_ais_decoder() -> None:
    source = create_source(IngestionSettings(source="recorded"))

    assert isinstance(source, LiveAisSource)
    assert source.name == "recorded"
    vessels = asyncio.run(collect_vessels(source))
    assert len(vessels) == 3
    assert {vessel.mmsi for vessel in vessels} == {
        "367123456",
        "367234567",
        "367345678",
    }

