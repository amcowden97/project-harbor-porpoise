"""Small dependency-free decoder for core NMEA AIS messages."""

from dataclasses import dataclass
from typing import TypeAlias

from app.ingestion.base import SourceDataError


class AisDecodeError(SourceDataError):
    """Raised when an NMEA AIS record cannot be decoded safely."""


@dataclass(frozen=True)
class AisPosition:
    message_type: int
    mmsi: str
    latitude: float
    longitude: float
    speed_knots: float | None
    course_degrees: float | None
    heading_degrees: float | None
    navigation_status: int | None
    utc_second: int | None


@dataclass(frozen=True)
class AisStaticData:
    message_type: int
    mmsi: str
    name: str | None = None
    callsign: str | None = None
    destination: str | None = None
    vessel_type_code: int | None = None


AisMessage: TypeAlias = AisPosition | AisStaticData


def _checksum(sentence: str) -> None:
    try:
        body, provided = sentence[1:].split("*", maxsplit=1)
        expected = 0
        for character in body:
            expected ^= ord(character)
        if expected != int(provided[:2], 16):
            raise AisDecodeError("invalid NMEA checksum")
    except (ValueError, IndexError) as exc:
        raise AisDecodeError("malformed NMEA checksum") from exc


def _six_bit_payload(payload: str, fill_bits: int) -> str:
    bits = ""
    for character in payload:
        value = ord(character) - 48
        if value > 40:
            value -= 8
        if not 0 <= value < 64:
            raise AisDecodeError("invalid AIS payload character")
        bits += f"{value:06b}"
    return bits[:-fill_bits] if fill_bits else bits


def _unsigned(bits: str, start: int, length: int) -> int:
    if len(bits) < start + length:
        raise AisDecodeError("AIS payload is too short")
    return int(bits[start : start + length], 2)


def _signed(bits: str, start: int, length: int) -> int:
    value = _unsigned(bits, start, length)
    return value - (1 << length) if value & (1 << (length - 1)) else value


def _text(bits: str, start: int, length: int) -> str | None:
    alphabet = "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_ !\"#$%&'()*+,-./0123456789:;<=>?"
    value = "".join(
        alphabet[_unsigned(bits, offset, 6)] for offset in range(start, start + length, 6)
    )
    cleaned = value.rstrip("@ ").strip()
    return cleaned or None


def _mmsi(bits: str) -> str:
    value = _unsigned(bits, 8, 30)
    if not 100_000_000 <= value <= 999_999_999:
        raise AisDecodeError("invalid AIS MMSI")
    return str(value)


def _coordinate(raw: int, *, latitude: bool) -> float:
    unavailable = 91 * 600_000 if latitude else 181 * 600_000
    if abs(raw) == unavailable:
        raise AisDecodeError("AIS coordinate is not available")
    value = raw / 600_000
    limit = 90 if latitude else 180
    if not -limit <= value <= limit:
        raise AisDecodeError("AIS coordinate is outside valid bounds")
    return value


def _optional_scaled(value: int, unavailable: int, divisor: float) -> float | None:
    return None if value >= unavailable else value / divisor


def _optional_heading(value: int) -> float | None:
    return None if value >= 511 else float(value)


def _optional_second(value: int) -> int | None:
    return value if value < 60 else None


def decode_payload(payload: str, fill_bits: int) -> AisMessage:
    """Decode a complete assembled AIS payload."""

    bits = _six_bit_payload(payload, fill_bits)
    message_type = _unsigned(bits, 0, 6)
    mmsi = _mmsi(bits)
    if message_type in {1, 2, 3}:
        return AisPosition(
            message_type=message_type,
            mmsi=mmsi,
            navigation_status=_unsigned(bits, 38, 4),
            speed_knots=_optional_scaled(_unsigned(bits, 50, 10), 1023, 10),
            longitude=_coordinate(_signed(bits, 61, 28), latitude=False),
            latitude=_coordinate(_signed(bits, 89, 27), latitude=True),
            course_degrees=_optional_scaled(_unsigned(bits, 116, 12), 3600, 10),
            heading_degrees=_optional_heading(_unsigned(bits, 128, 9)),
            utc_second=_optional_second(_unsigned(bits, 137, 6)),
        )
    if message_type == 18:
        return AisPosition(
            message_type=message_type,
            mmsi=mmsi,
            navigation_status=None,
            speed_knots=_optional_scaled(_unsigned(bits, 46, 10), 1023, 10),
            longitude=_coordinate(_signed(bits, 57, 28), latitude=False),
            latitude=_coordinate(_signed(bits, 85, 27), latitude=True),
            course_degrees=_optional_scaled(_unsigned(bits, 112, 12), 3600, 10),
            heading_degrees=_optional_heading(_unsigned(bits, 124, 9)),
            utc_second=_optional_second(_unsigned(bits, 133, 6)),
        )
    if message_type == 5:
        return AisStaticData(
            message_type=message_type,
            mmsi=mmsi,
            callsign=_text(bits, 70, 42),
            name=_text(bits, 112, 120),
            vessel_type_code=_unsigned(bits, 232, 8),
            destination=_text(bits, 302, 120),
        )
    if message_type == 24:
        part = _unsigned(bits, 38, 2)
        if part == 0:
            return AisStaticData(message_type=message_type, mmsi=mmsi, name=_text(bits, 40, 120))
        if part == 1:
            return AisStaticData(
                message_type=message_type,
                mmsi=mmsi,
                vessel_type_code=_unsigned(bits, 40, 8),
                callsign=_text(bits, 90, 42),
            )
        raise AisDecodeError("invalid AIS type 24 part number")
    raise AisDecodeError(f"unsupported AIS message type {message_type}")


class NmeaAisDecoder:
    """Validate NMEA sentences and assemble multipart AIS payloads."""

    def __init__(self) -> None:
        self._fragments: dict[tuple[str, str, str], dict[int, str]] = {}

    def decode(self, sentence: str) -> AisMessage | None:
        if not sentence.startswith(("!AIVDM,", "!AIVDO,")):
            raise AisDecodeError("record is not an AIS NMEA sentence")
        _checksum(sentence)
        fields = sentence[1 : sentence.index("*")].split(",")
        try:
            total = int(fields[1])
            number = int(fields[2])
            sequence = fields[3]
            channel = fields[4]
            payload = fields[5]
            fill_bits = int(fields[6])
        except (IndexError, ValueError) as exc:
            raise AisDecodeError("malformed AIS NMEA fields") from exc
        if total < 1 or not 1 <= number <= total or not 0 <= fill_bits <= 5:
            raise AisDecodeError("invalid AIS fragment metadata")
        if total == 1:
            return decode_payload(payload, fill_bits)
        if not sequence:
            raise AisDecodeError("multipart AIS message is missing a sequence identifier")
        key = (fields[0], sequence, channel)
        fragments = self._fragments.setdefault(key, {})
        fragments[number] = payload
        if len(fragments) != total:
            return None
        try:
            assembled = "".join(fragments[index] for index in range(1, total + 1))
        except KeyError:
            return None
        finally:
            if len(fragments) == total:
                self._fragments.pop(key, None)
        return decode_payload(assembled, fill_bits)
