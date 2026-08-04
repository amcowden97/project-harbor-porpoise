"""FastAPI entry point for Harbor Porpoise."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, get_settings
from app.ingestion.fixture import FixtureVesselSource
from app.ingestion.live import LiveAisSource
from app.ingestion.manager import IngestionManager, create_source
from app.ingestion.store import LatestVesselStore
from app.models import MapConfiguration, VesselCollection

settings = get_settings()
source = create_source(settings.ingestion)
initial_vessels = source.load() if isinstance(source, FixtureVesselSource) else []
vessel_store = LatestVesselStore(
    initial_vessels,
    expiry_seconds=(
        settings.ingestion.vessel_expiry_seconds
        if isinstance(source, LiveAisSource)
        else None
    ),
)
ingestion_manager = IngestionManager(source, vessel_store)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Run exactly one ingestion consumer for the application lifecycle."""

    await ingestion_manager.start()
    try:
        yield
    finally:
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

    return {"status": "ok"}


@app.get("/health/ingestion")
def ingestion_health() -> dict[str, dict[str, object]]:
    """Report source-safe ingestion operational details."""

    return {"ingestion": ingestion_manager.health()}


@app.get("/api/v1/vessels", response_model=VesselCollection)
def vessels() -> VesselCollection:
    """Return the latest known observation for each vessel."""

    return VesselCollection(vessels=vessel_store.list())


@app.get("/api/v1/map-config", response_model=MapConfiguration)
def map_configuration() -> MapConfiguration:
    """Return display settings without coupling the UI to a specific region."""

    return MapConfiguration(
        station_name=settings.station_name,
        latitude=settings.latitude,
        longitude=settings.longitude,
        zoom=settings.map_zoom,
    )
