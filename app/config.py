"""Application configuration loaded from the repository TOML file."""

from functools import lru_cache
from pathlib import Path
import tomllib

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseModel):
    """Geographic and display settings for this station."""

    station_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    default_radius_miles: float = Field(gt=0)


@lru_cache
def get_settings() -> Settings:
    """Read and validate settings once per application process."""

    settings_path = PROJECT_ROOT / "config" / "settings.toml"
    with settings_path.open("rb") as settings_file:
        return Settings.model_validate(tomllib.load(settings_file))

