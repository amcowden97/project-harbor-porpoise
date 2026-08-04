"""Canonical schemas shared by all Harbor Porpoise vessel sources."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Vessel(BaseModel):
    """The canonical vessel representation required from every data source."""

    model_config = ConfigDict(extra="forbid")

    mmsi: str = Field(pattern=r"^\d{9}$")
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_knots: float = Field(ge=0)
    course_degrees: float = Field(ge=0, lt=360)
    vessel_type: str = Field(min_length=1)
    observed_at: datetime


class VesselCollection(BaseModel):
    """API envelope for vessel responses."""

    vessels: list[Vessel]


class MapConfiguration(BaseModel):
    """Public, source-neutral settings used to initialize the dashboard map."""

    station_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    zoom: float = Field(ge=0, le=22)


class ReplayControl(BaseModel):
    """Partial update to the historical playback clock."""

    paused: bool | None = None
    speed: float | None = Field(default=None, gt=0)
    seek: datetime | None = None


class ReplayStatus(BaseModel):
    """Current playback state and recorded time bounds."""

    available: bool
    start_at: datetime | None
    end_at: datetime | None
    cursor_at: datetime | None
    speed: float
    paused: bool
    allowed_speeds: list[float]
