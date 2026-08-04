# Architecture

## Frontend

FastAPI serves a static MapLibre dashboard at `/`. The frontend reads vessel
data only from `GET /api/v1/vessels`; it has no knowledge of fixture paths,
ingestion adapters, replay data, database tables, or repository implementations.
Its initial viewport comes from `GET /api/v1/map-config`, allowing another
deployment to select a different region without editing browser code.

The browser code is split by responsibility: `vessel-data.js` owns API loading
and polling, `map.js` owns MapLibre and marker lifecycle, `vessel-panel.js` owns
selection details and statistics, and `dashboard.js` coordinates them. The
disabled toolbar reserves stable layout space for future search, filters,
layers, and replay controls; those capabilities are not implemented here.

MapLibre GL JS 5.6.1 JavaScript and CSS currently load from the public unpkg
CDN. The dark basemap style and its tiles load from CARTO's online service, so
the dashboard requires browser internet access. Vendoring MapLibre and choosing
offline or self-hosted tiles are explicitly deferred.

## Backend

FastAPI owns HTTP routing, OpenAPI documentation, response validation, and the
versioned API contract. Pydantic defines the canonical vessel schema. Runtime
configuration is validated from `config/settings.toml`; paths are resolved
relative to the installed application instead of the caller's working
directory, which keeps Windows, Linux, local, and container behavior aligned.

## Database

SQLAlchemy 2 maps the canonical vessel model to SQLite. The `vessels` table is
keyed by MMSI and retains the newest accepted observation for each vessel. Every
accepted update is also appended to `vessel_observations`. Composite indexes on
`(observed_at, mmsi)` and `(mmsi, observed_at)` support chronological and
latest-per-vessel snapshot queries without scanning the live table.
API and ingestion containers share a named volume, so vessel state survives
process and container restarts. The initial idempotent schema is documented in
`migrations/001_create_vessels.sql`.

## Ingestion pipeline

Fixture, recorded-file, replay, and live TCP sources normalize observations and
validate them as `app.models.Vessel`. Raw NMEA transport is separate from AIS
decoding and normalization. The persistent store rejects stale updates and
keeps the latest observation for each MMSI. The API reads canonical database
records and never exposes a source-specific payload.

```text
provider/source -> AIS decode -> Vessel validation -> SQLite -> /api/v1
```

The recorded provider performs one pass with no pacing or looping. It and a
future receiver use the same decoder, normalization, database, and REST API
boundaries, so changing transports does not change downstream contracts.

## Historical replay

Replay is a read-only projection over `vessel_observations`. It never invokes a
source, ingestion manager, decoder, or live-store update, so seeking and playback
cannot modify live vessel state. A process-local controller advances a virtual UTC
cursor from a monotonic clock. Pause, resume, seeking, and the supported 1x, 2x,
5x, and 10x speeds only change that virtual clock.

```text
vessel_observations -> indexed snapshot query -> replay clock -> /api/v1/replay/vessels
```

- `GET /api/v1/replay` returns availability, recorded bounds, cursor, and speed.
- `PATCH /api/v1/replay` accepts any of `paused`, `speed`, and `seek`.
- `GET /api/v1/replay/vessels` returns the same `VesselCollection` envelope as
  `GET /api/v1/vessels`, at the current cursor.

For example, start at five-times speed by sending
`{"seek":"2026-07-30T16:00:00Z","speed":5,"paused":false}` to the PATCH endpoint.
The Dashboard can switch modes by changing only its vessel URL; rendering and the
canonical model remain unchanged. The observation table is also an extension point
for future session metadata and time-aligned overlays.

## Future plugins

Integrations should sit behind small adapter interfaces at the ingestion or
repository boundaries. Plugins may add sources or downstream consumers, but
must not change the canonical vessel contract without an intentional API
version change. Maps, wildlife, authentication, notifications, and mobile
clients remain separate future concerns.

## Definition of done

- A clean clone builds and starts with `docker compose up --build`.
- The service is reachable at `http://localhost:8000`.
- `/health` returns a successful status response.
- `/api/v1/vessels` returns all five validated fixtures.
- Unit and API tests pass.
- Ruff reports no lint violations.
- GitHub Actions runs the same checks on supported Python versions.
- Setup and operation are documented for Windows and Linux.

For milestone status and deliberately deferred work, continue to the
[project roadmap](roadmap.md) and [known issues](known-issues.md).
