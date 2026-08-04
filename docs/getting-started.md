# Harbor Porpoise RC1 getting started

Harbor Porpoise RC1 is a local software release candidate. Its official data
path is a recorded AIS capture persisted to SQLite. Physical AIS receiver and
RTL-SDR setup are intentionally outside RC1.

## Local installation

Requirements: Python 3.11 or newer and browser internet access for MapLibre and
basemap assets.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`. The checked-in configuration starts in fixture
mode with five vessels. Check `/health`, `/health/ingestion`, and
`/api/v1/vessels` to confirm readiness.

## Docker installation

```powershell
docker compose config
docker compose up --build
```

Compose runs a one-pass `ingestion` service before the API. Both use the named
`vessel-data` volume, so SQLite survives `docker compose down` and subsequent
startup. Verify persistence by comparing `/api/v1/vessels` before and after
`docker compose restart api`. `docker compose down --volumes` intentionally
deletes the data. Docker is unavailable on the integration host, so final
execution remains required in a Docker-capable review environment.

## Recorded AIS captures

The bundled `data/recorded/ais_capture.jsonl` contains timestamped NMEA AIS
sentences. Import it locally with:

```powershell
$env:HARBOR_PORPOISE_DATABASE_URL="sqlite:///data/harbor_porpoise.db"
$env:HARBOR_PORPOISE_INGESTION_SOURCE="recorded"
$env:HARBOR_PORPOISE_RECORDED_FILE="data/recorded/ais_capture.jsonl"
python -m app.ingestion.service
```

Then run the API against the imported database without another consumer:

```powershell
$env:HARBOR_PORPOISE_INGESTION_ENABLED="false"
python -m uvicorn app.main:app --reload
```

Each non-empty capture line is JSON containing a timezone-aware `received_at`
and raw NMEA `payload`. Accepted data updates `vessels` and appends to
`vessel_observations`; invalid records are counted and skipped.

## Historical replay

Replay reads persisted observations without modifying the live vessel table.

```powershell
$status = Invoke-RestMethod http://127.0.0.1:8000/api/v1/replay
$body = @{ seek=$status.start_at; speed=5; paused=$false } | ConvertTo-Json
Invoke-RestMethod -Method Patch -ContentType application/json `
  -Body $body http://127.0.0.1:8000/api/v1/replay
Invoke-RestMethod http://127.0.0.1:8000/api/v1/replay/vessels
```

Allowed speeds are 1×, 2×, 5×, and 10×. Seeks must be timezone-aware and inside
the available range. Playback pauses automatically at the end.

## Configuration

Defaults live in `config/settings.toml`; environment overrides are read at
startup.

| Setting | Environment override | Purpose |
| --- | --- | --- |
| `ingestion.source` | `HARBOR_PORPOISE_INGESTION_SOURCE` | `fixture`, `recorded`, `replay`, or `live` |
| `ingestion.enabled` | `HARBOR_PORPOISE_INGESTION_ENABLED` | API-process ingestion lifecycle |
| `ingestion.recorded_file` | `HARBOR_PORPOISE_RECORDED_FILE` | Recorded JSONL path |
| `ingestion.replay_speed` | `HARBOR_PORPOISE_REPLAY_SPEED` | Source-replay speed |
| `ingestion.replay_loop` | `HARBOR_PORPOISE_REPLAY_LOOP` | Source-replay looping |
| `ingestion.vessel_expiry_seconds` | `HARBOR_PORPOISE_VESSEL_EXPIRY_SECONDS` | Live-state expiry |
| `ingestion.reconnect_seconds` | `HARBOR_PORPOISE_RECONNECT_SECONDS` | TCP reconnect interval |
| `ingestion.live.*` | `HARBOR_PORPOISE_LIVE_*` | Live provider endpoint |
| `ingestion.region.*` | `HARBOR_PORPOISE_REGION_*` | Optional geographic filter |
| `database.url` | `HARBOR_PORPOISE_DATABASE_URL` | SQLAlchemy SQLite URL |
| `logging.level` | `HARBOR_PORPOISE_LOG_LEVEL` | Structured log severity |

Map center/zoom come from `/api/v1/map-config`. See
[architecture.md](architecture.md), [backend-pipeline.md](backend-pipeline.md),
and [live-ais-development.md](live-ais-development.md) for deeper design detail.

## Development checks

```powershell
python -m pytest
python -m ruff check .
git diff --check
```

See [troubleshooting.md](troubleshooting.md) and
[known-issues.md](known-issues.md) before filing an RC1 issue.

