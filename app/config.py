"""Application configuration loaded from the repository TOML file."""

import tomllib
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class IngestionSettings(BaseModel):
    """Configuration for the active vessel observation source."""

    source: str = "fixture"
    fixture_file: Path = Path("data/fixtures/vessels.json")
    replay_file: Path = Path("data/fixtures/ais_replay.jsonl")
    replay_speed: float = Field(default=1.0, gt=0)
    replay_loop: bool = True

    def resolve_path(self, path: Path) -> Path:
        """Resolve a configured data path relative to the project root."""

        return path if path.is_absolute() else PROJECT_ROOT / path


class Settings(BaseModel):
    """Geographic and display settings for this station."""

    station_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    default_radius_miles: float = Field(gt=0)
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)


@lru_cache
def get_settings() -> Settings:
    """Read and validate settings once per application process."""

    settings_path = PROJECT_ROOT / "config" / "settings.toml"
    with settings_path.open("rb") as settings_file:
        return Settings.model_validate(tomllib.load(settings_file))
