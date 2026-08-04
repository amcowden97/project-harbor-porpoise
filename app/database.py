"""SQLAlchemy database schema and lifecycle helpers."""

from datetime import UTC, datetime
from functools import lru_cache

from sqlalchemy import DateTime, Float, Index, Integer, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base for Harbor Porpoise database tables."""


class VesselRecord(Base):
    """Latest canonical observation for one MMSI."""

    __tablename__ = "vessels"

    mmsi: Mapped[str] = mapped_column(String(9), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    speed_knots: Mapped[float] = mapped_column(Float, nullable=False)
    course_degrees: Mapped[float] = mapped_column(Float, nullable=False)
    vessel_type: Mapped[str] = mapped_column(String(64), nullable=False)
    observed_at: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class VesselObservationRecord(Base):
    """Immutable canonical observation available to historical replay."""

    __tablename__ = "vessel_observations"
    __table_args__ = (
        Index("ix_observations_time_mmsi", "observed_at", "mmsi"),
        Index("ix_observations_mmsi_time", "mmsi", "observed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mmsi: Mapped[str] = mapped_column(String(9), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    speed_knots: Mapped[float] = mapped_column(Float, nullable=False)
    course_degrees: Mapped[float] = mapped_column(Float, nullable=False)
    vessel_type: Mapped[str] = mapped_column(String(64), nullable=False)
    observed_at: Mapped[str] = mapped_column(String(32), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


@lru_cache
def get_engine() -> Engine:
    """Create the configured process-wide database engine."""

    url = get_settings().database.url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


def create_schema(engine: Engine | None = None) -> None:
    """Create missing tables without destroying existing observations."""

    Base.metadata.create_all(engine or get_engine())


def session_factory(engine: Engine | None = None) -> sessionmaker:
    """Return sessions bound to the selected engine."""

    return sessionmaker(bind=engine or get_engine(), expire_on_commit=False)
