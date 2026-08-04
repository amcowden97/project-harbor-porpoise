# Harbor Porpoise

Harbor Porpoise is a local maritime awareness application. This repository
currently contains the foundation: a FastAPI service and a small fixture data
set representing vessels near Bremerton, Washington.

## Run with Docker

Docker Desktop (Windows/macOS) or Docker Engine with the Compose plugin (Linux)
is required.

```sh
docker compose up --build
```

Open <http://localhost:8000>. Health status is available at
<http://localhost:8000/health>, and fixture vessels at
<http://localhost:8000/api/v1/vessels>.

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
