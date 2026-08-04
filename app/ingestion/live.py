"""Normalize decoded provider messages into live vessel observations."""

from collections.abc import AsyncIterator
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta

from app.config import RegionSettings
from app.ingestion.ais import AisDecodeError, AisPosition, AisStaticData, NmeaAisDecoder
from app.ingestion.base import VesselSource
from app.ingestion.normalization import NormalizationError, normalize_vessel
from app.ingestion.providers.base import LiveAisProvider
from app.models import Vessel


@dataclass
class LiveSourceHealth:
    last_position_accepted_at: datetime | None = None
    positions_accepted: int = 0
    malformed_messages: int = 0
    region_rejections: int = 0


def _vessel_type(code: int | None) -> str:
    if code is None or code == 0:
        return "unknown"
    if 20 <= code < 30:
        return "wing in ground"
    if 30 <= code < 40:
        return "special craft"
    if 40 <= code < 50:
        return "high speed craft"
    if 60 <= code < 70:
        return "passenger"
    if 70 <= code < 80:
        return "cargo"
    if 80 <= code < 90:
        return "tanker"
    return "other"


class LiveAisSource(VesselSource):
    """Decode a raw live provider stream and emit canonical positions."""

    def __init__(
        self,
        provider: LiveAisProvider,
        *,
        source_name: str = "live",
        region: RegionSettings | None = None,
        decoder: NmeaAisDecoder | None = None,
    ) -> None:
        self.provider = provider
        self._source_name = source_name
        self.region = region or RegionSettings()
        self.decoder = decoder or NmeaAisDecoder()
        self._metadata: dict[str, AisStaticData] = {}
        self._positions: dict[str, Vessel] = {}
        self._health = LiveSourceHealth()
        self.last_observation_is_position = False

    @property
    def name(self) -> str:
        return self._source_name

    async def stream(self) -> AsyncIterator[Vessel]:
        async for raw in self.provider.messages():
            try:
                decoded = self.decoder.decode(raw.payload)
                if decoded is None:
                    continue
                if isinstance(decoded, AisStaticData):
                    enriched = self._apply_metadata(decoded)
                    if enriched is not None:
                        self.last_observation_is_position = False
                        yield enriched
                    continue
                vessel = self._position(decoded, raw.received_at)
            except (AisDecodeError, NormalizationError, TypeError, ValueError):
                self._health.malformed_messages += 1
                continue
            if self.region.enabled and not self.region.contains(
                vessel.latitude, vessel.longitude
            ):
                self._health.region_rejections += 1
                continue
            self._positions[vessel.mmsi] = vessel
            self.last_observation_is_position = True
            yield vessel

    def _position(self, position: AisPosition, received_at: datetime) -> Vessel:
        if position.speed_knots is None or position.course_degrees is None:
            raise NormalizationError("live position is missing speed or course")
        metadata = self._metadata.get(position.mmsi)
        observed_at = received_at
        if position.utc_second is not None:
            same_minute = received_at.replace(
                second=position.utc_second,
                microsecond=0,
            )
            observed_at = min(
                (
                    same_minute - timedelta(minutes=1),
                    same_minute,
                    same_minute + timedelta(minutes=1),
                ),
                key=lambda candidate: abs(candidate - received_at),
            )
        return normalize_vessel(
            {
                "mmsi": position.mmsi,
                "name": metadata.name if metadata and metadata.name else f"MMSI {position.mmsi}",
                "latitude": position.latitude,
                "longitude": position.longitude,
                "speed_knots": position.speed_knots,
                "course_degrees": position.course_degrees,
                "heading": position.heading_degrees,
                "vessel_type": _vessel_type(
                    metadata.vessel_type_code if metadata else None
                ),
                "observed_at": observed_at,
            },
            source=self.name,
        )

    def _apply_metadata(self, metadata: AisStaticData) -> Vessel | None:
        current_metadata = self._metadata.get(metadata.mmsi)
        if current_metadata is not None:
            metadata = AisStaticData(
                message_type=metadata.message_type,
                mmsi=metadata.mmsi,
                name=metadata.name or current_metadata.name,
                callsign=metadata.callsign or current_metadata.callsign,
                destination=metadata.destination or current_metadata.destination,
                vessel_type_code=metadata.vessel_type_code
                if metadata.vessel_type_code is not None
                else current_metadata.vessel_type_code,
            )
        self._metadata[metadata.mmsi] = metadata
        current = self._positions.get(metadata.mmsi)
        if current is None:
            return None
        enriched = current.model_copy(
            update={
                "name": metadata.name or current.name,
                "vessel_type": _vessel_type(metadata.vessel_type_code),
            }
        )
        self._positions[metadata.mmsi] = enriched
        return enriched

    async def close(self) -> None:
        await self.provider.close()

    def health(self) -> dict[str, object]:
        provider_health = self.provider.health()
        provider_rejections = int(provider_health.pop("provider_rejected_messages", 0))
        health = asdict(self._health)
        health["malformed_messages"] += provider_rejections
        return {**provider_health, **health}
