"""Application configuration loaded from the repository TOML file."""

import os
import tomllib
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class LiveSettings(BaseModel):
    """Settings for a provider-neutral live AIS feed."""

    provider: str = "tcp"
    host: str = "127.0.0.1"
    port: int = Field(default=10110, ge=1, le=65535)
    max_line_bytes: int = Field(default=1024, ge=128, le=65536)


class RegionSettings(BaseModel):
    """Optional Puget Sound live-message bounding box."""

    enabled: bool = False
    min_latitude: float = Field(default=46.8, ge=-90, le=90)
    max_latitude: float = Field(default=49.1, ge=-90, le=90)
    min_longitude: float = Field(default=-124.0, ge=-180, le=180)
    max_longitude: float = Field(default=-121.5, ge=-180, le=180)

    @model_validator(mode="after")
    def validate_bounds(self) -> "RegionSettings":
        if self.min_latitude > self.max_latitude:
            raise ValueError("minimum latitude must not exceed maximum latitude")
        if self.min_longitude > self.max_longitude:
            raise ValueError("minimum longitude must not exceed maximum longitude")
        return self

    def contains(self, latitude: float, longitude: float) -> bool:
        return (
            self.min_latitude <= latitude <= self.max_latitude
            and self.min_longitude <= longitude <= self.max_longitude
        )


class IngestionSettings(BaseModel):
    """Configuration for the active vessel observation source."""

    source: str = "fixture"
    enabled: bool = True
    recorded_file: Path = Path("data/recorded/ais_capture.jsonl")
    fixture_file: Path = Path("data/fixtures/vessels.json")
    replay_file: Path = Path("data/fixtures/ais_replay.jsonl")
    replay_speed: float = Field(default=1.0, gt=0)
    replay_loop: bool = True
    vessel_expiry_seconds: float = Field(default=900, gt=0)
    reconnect_seconds: float = Field(default=10, gt=0)
    live: LiveSettings = Field(default_factory=LiveSettings)
    region: RegionSettings = Field(default_factory=RegionSettings)

    def resolve_path(self, path: Path) -> Path:
        """Resolve a configured data path relative to the project root."""

        return path if path.is_absolute() else PROJECT_ROOT / path


class DatabaseSettings(BaseModel):
    """Persistent database connection settings."""

    url: str = "sqlite:///data/harbor_porpoise.db"


class LoggingSettings(BaseModel):
    """Structured service logging settings."""

    level: str = "INFO"


class Settings(BaseModel):
    """Geographic, data, and operational settings for this station."""

    station_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    map_zoom: float = Field(default=9.5, ge=0, le=22)
    default_radius_miles: float = Field(gt=0)
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


@lru_cache
def get_settings() -> Settings:
    """Read and validate settings once per application process."""

    settings_path = PROJECT_ROOT / "config" / "settings.toml"
    with settings_path.open("rb") as settings_file:
        values = tomllib.load(settings_file)
    ingestion = values.setdefault("ingestion", {})
    live = ingestion.setdefault("live", {})
    database = values.setdefault("database", {})
    logging_settings = values.setdefault("logging", {})

    def boolean(value: str) -> bool:
        if value.lower() in {"1", "true", "yes", "on"}:
            return True
        if value.lower() in {"0", "false", "no", "off"}:
            return False
        raise ValueError(f"invalid boolean environment value: {value!r}")

    region = ingestion.setdefault("region", {})
    overrides: dict[
        str, tuple[dict[str, object], str, Callable[[str], object]]
    ] = {
        "HARBOR_PORPOISE_INGESTION_SOURCE": (ingestion, "source", str),
        "HARBOR_PORPOISE_INGESTION_ENABLED": (ingestion, "enabled", boolean),
        "HARBOR_PORPOISE_RECORDED_FILE": (ingestion, "recorded_file", Path),
        "HARBOR_PORPOISE_DATABASE_URL": (database, "url", str),
        "HARBOR_PORPOISE_LOG_LEVEL": (logging_settings, "level", str),
        "HARBOR_PORPOISE_REPLAY_SPEED": (ingestion, "replay_speed", float),
        "HARBOR_PORPOISE_REPLAY_LOOP": (ingestion, "replay_loop", boolean),
        "HARBOR_PORPOISE_VESSEL_EXPIRY_SECONDS": (
            ingestion,
            "vessel_expiry_seconds",
            float,
        ),
        "HARBOR_PORPOISE_RECONNECT_SECONDS": (ingestion, "reconnect_seconds", float),
        "HARBOR_PORPOISE_LIVE_PROVIDER": (live, "provider", str),
        "HARBOR_PORPOISE_LIVE_HOST": (live, "host", str),
        "HARBOR_PORPOISE_LIVE_PORT": (live, "port", int),
        "HARBOR_PORPOISE_REGION_ENABLED": (region, "enabled", boolean),
        "HARBOR_PORPOISE_REGION_MIN_LATITUDE": (region, "min_latitude", float),
        "HARBOR_PORPOISE_REGION_MAX_LATITUDE": (region, "max_latitude", float),
        "HARBOR_PORPOISE_REGION_MIN_LONGITUDE": (region, "min_longitude", float),
        "HARBOR_PORPOISE_REGION_MAX_LONGITUDE": (region, "max_longitude", float),
    }
    for environment_name, (target, key, converter) in overrides.items():
        if value := os.getenv(environment_name):
            target[key] = converter(value)
    return Settings.model_validate(values)
