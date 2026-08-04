# Harbor Porpoise

Harbor Porpoise is a local maritime awareness application. This repository
currently contains the foundation: a FastAPI service and a small fixture data
set representing vessels near Bremerton, Washington.

For a complete first-run guide, recorded-capture workflow, configuration
reference, and troubleshooting, see [RC1 getting started](docs/getting-started.md).

## Run with Docker

Docker Desktop (Windows/macOS) or Docker Engine with the Compose plugin (Linux)
is required.

```sh
docker compose up --build
```

Open <http://localhost:8000>. Health status is available at
<http://localhost:8000/health>, and persisted vessels at
<http://localhost:8000/api/v1/vessels>.

Docker imports the bundled recorded NMEA AIS capture into a persistent SQLite
volume before starting the API. See [docs/backend-pipeline.md](docs/backend-pipeline.md)
for the capture format, configuration variables, persistence behavior, and
service boundaries.

Accepted observations are also retained for historical playback. Use
`GET /api/v1/replay` for the recorded range and playback state,
`PATCH /api/v1/replay` to pause, seek, or change speed, and
`GET /api/v1/replay/vessels` for the snapshot at the replay cursor. The replay
architecture is documented in [docs/architecture.md](docs/architecture.md#historical-replay).

The dashboard opens on a Puget Sound overview. Select any vessel marker to see
its name, MMSI, position, speed, course, and observation timestamp. The layout
adapts to desktop and mobile screens. Its viewport is configured in
`config/settings.toml`, so deployments can target another region without
changing frontend code.

## Dashboard network requirements

The current dashboard requires browser internet access. MapLibre GL JS 5.6.1
JavaScript and CSS are loaded from the public unpkg CDN, and the dark basemap
style and tiles are loaded from CARTO's online basemap service. The vessel API
and application server remain local.

Offline MapLibre assets and offline or self-hosted tiles are deferred future
work. Roadmap:

- Vendor MapLibre assets locally and design an offline-compatible basemap strategy.

## Local development

Python 3.11 or newer is required.

```sh
python -m venv .venv
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload
```

Run the checks:

```sh
python -m pytest
python -m ruff check .
```
