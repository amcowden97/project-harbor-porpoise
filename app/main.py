"""FastAPI entry point for Harbor Porpoise."""

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, get_settings
from app.models import VesselCollection
from app.repository import load_fixture_vessels

settings = get_settings()

app = FastAPI(
    title=settings.station_name,
    description="Local maritime awareness near Bremerton, Washington.",
    version="0.1.0",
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


@app.get("/api/v1/vessels", response_model=VesselCollection)
def vessels() -> VesselCollection:
    """Return vessels from the development fixture data source."""

    return VesselCollection(vessels=load_fixture_vessels())
