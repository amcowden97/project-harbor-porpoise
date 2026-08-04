# RC1 troubleshooting

## The dashboard has no vessels

Check `/health`, `/health/ingestion`, and `/api/v1/vessels`. For Compose,
inspect `docker compose logs ingestion`. Locally, confirm the worker and API use
the same `HARBOR_PORPOISE_DATABASE_URL`.

## SQLite cannot be opened

Its parent directory must exist and be writable. Container URLs use four
slashes for absolute paths: `sqlite:////var/lib/harbor-porpoise/harbor.db`.
Worker and API must mount the same volume there.

## Recorded ingestion fails

Confirm `HARBOR_PORPOISE_RECORDED_FILE` resolves from the repository root.
Lines need a timezone-aware `received_at` and NMEA `payload`. A missing file or
failed ingestion task makes the worker exit nonzero; malformed individual
records are counted and skipped.

## Replay is unavailable or seek returns 422

Run recorded ingestion first to populate `vessel_observations`. Seek inside the
range returned by `/api/v1/replay`, include a timezone, and use an advertised
speed.

## State differs after restart

The Compose volume intentionally persists. `docker compose down` retains it;
`docker compose down --volumes` deliberately resets it. Older and duplicate
observations cannot replace current state.

## The basemap is blank but counts remain

MapLibre and Carto/OpenStreetMap are remote browser dependencies. Check network
access and content blockers. The dashboard should show degraded messaging
without crashing.

## Pytest cannot create Windows temp files

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP="$PWD\.tmp"
$env:TMP="$PWD\.tmp"
python -m pytest
Remove-Item -Recurse -Force .tmp
```

The Starlette `TestClient` deprecation warning is tracked technical debt, not a
test failure.

If these steps do not resolve a reproducible problem, use the repository bug
report template and include sanitized environment details and logs.
