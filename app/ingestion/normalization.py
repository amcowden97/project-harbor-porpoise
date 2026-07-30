"""Convert source records into the canonical vessel schema."""

from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError

from app.ingestion.base import SourceDataError
from app.models import Vessel


class NormalizationError(SourceDataError):
    """Raised when a source record cannot become a canonical vessel."""


def _utc_timestamp(value: Any) -> datetime:
    if value is None:
        raise NormalizationError("observation timestamp is required")
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )
    except (TypeError, ValueError) as exc:
        raise NormalizationError(f"invalid observation timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise NormalizationError("observation timestamp must include a timezone")
    return parsed.astimezone(UTC)


def normalize_vessel(record: dict[str, Any], *, source: str) -> Vessel:
    """Normalize common AIS field aliases and validate the canonical model."""

    try:
        mmsi = str(record["mmsi"]).strip()
        name = str(record["name"]).strip()
        latitude = float(record.get("latitude", record.get("lat")))
        longitude = float(record.get("longitude", record.get("lon")))
        speed = float(record.get("speed_knots", record.get("sog")))
        course = float(record.get("course_degrees", record.get("cog")))
        vessel_type = str(record["vessel_type"]).strip().lower()
        observed_at = _utc_timestamp(record.get("observed_at", record.get("timestamp")))
    except (KeyError, TypeError, ValueError) as exc:
        raise NormalizationError(f"{source} record is malformed: {exc}") from exc

    heading = record.get("heading_degrees", record.get("heading"))
    if heading is not None:
        try:
            heading_value = float(heading)
        except (TypeError, ValueError) as exc:
            raise NormalizationError(f"invalid heading: {heading!r}") from exc
        if not 0 <= heading_value < 360:
            raise NormalizationError(f"heading must be between 0 and 360: {heading!r}")

    try:
        return Vessel(
            mmsi=mmsi,
            name=name,
            latitude=latitude,
            longitude=longitude,
            speed_knots=speed,
            course_degrees=course,
            vessel_type=vessel_type,
            observed_at=observed_at,
        )
    except ValidationError as exc:
        raise NormalizationError(f"invalid {source} vessel record: {exc}") from exc
