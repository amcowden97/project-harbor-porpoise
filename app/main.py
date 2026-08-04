"""FastAPI entry point for Harbor Porpoise."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, get_settings
from app.database import get_engine
from app.ingestion.database_store import DatabaseVesselStore
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.manager import IngestionManager, create_source
from app.logging import configure_logging
from app.models import MapConfiguration, ReplayControl, ReplayStatus, VesselCollection
from app.replay import HistoricalVesselRepository, ReplayController

settings = get_settings()
configure_logging(settings.logging.level)
source = create_source(settings.ingestion)
initial_vessels = source.load() if isinstance(source, FixtureVesselSource) else []
vessel_store = DatabaseVesselStore(
    get_engine(),
    expiry_seconds=(
        settings.ingestion.vessel_expiry_seconds
        if settings.ingestion.source == "live"
        else None
    ),
)
for initial_vessel in initial_vessels:
    vessel_store.update(initial_vessel)
ingestion_manager = IngestionManager(source, vessel_store)
replay_controller = ReplayController(HistoricalVesselRepository(get_engine()))


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Run exactly one ingestion consumer for the application lifecycle."""

    if settings.ingestion.enabled:
        await ingestion_manager.start()
    try:
        yield
    finally:
        if settings.ingestion.enabled:
            await ingestion_manager.stop()

app = FastAPI(
    title=settings.station_name,
    description="Local maritime awareness near Bremerton, Washington.",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "app" / "static"), name="static")


@app.get("/", response_class=FileResponse)
def homepage() -> FileResponse:
    """Serve the harbor map dashboard."""

    return FileResponse(PROJECT_ROOT / "app" / "templates" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    """Report whether the API process is ready to serve requests."""

    vessel_store.healthy()
    return {"status": "ok"}


@app.get("/health/ingestion")
def ingestion_health() -> dict[str, dict[str, object]]:
    """Report source-safe ingestion operational details."""

    return {"ingestion": ingestion_manager.health()}


@app.get("/api/v1/vessels", response_model=VesselCollection)
def vessels() -> VesselCollection:
    """Return the latest known observation for each vessel."""

    return VesselCollection(vessels=vessel_store.list())


@app.get("/api/v1/replay/vessels", response_model=VesselCollection)
def replay_vessels() -> VesselCollection:
    """Mirror the live vessel envelope at the current replay cursor."""

    return VesselCollection(vessels=replay_controller.vessels())


@app.get("/api/v1/replay", response_model=ReplayStatus)
def replay_status() -> ReplayStatus:
    """Return playback state and the available historical time range."""

    return ReplayStatus.model_validate(replay_controller.status())


@app.patch("/api/v1/replay", response_model=ReplayStatus)
def control_replay(control: ReplayControl) -> ReplayStatus:
    """Pause, resume, change speed, or seek the replay clock."""

    try:
        status = replay_controller.configure(
            paused=control.paused, speed=control.speed, seek=control.seek
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ReplayStatus.model_validate(status)


@app.get("/api/v1/map-config", response_model=MapConfiguration)
def map_configuration() -> MapConfiguration:
    """Return display settings without coupling the UI to a specific region."""

    return MapConfiguration(
        station_name=settings.station_name,
        latitude=settings.latitude,
        longitude=settings.longitude,
        zoom=settings.map_zoom,
    )
