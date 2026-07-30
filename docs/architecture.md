# Architecture

## Frontend

FastAPI serves a static MapLibre dashboard at `/`. The frontend reads vessel
data only from `GET /api/v1/vessels`; it has no knowledge of fixture paths,
ingestion adapters, replay data, database tables, or repository implementations.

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

SQLAlchemy 2 is the selected persistence abstraction, but Sprint 1 deliberately
does not create tables or a database connection. Future migrations belong in
`migrations/`. Until persistence is introduced, the repository adapter reads
validated records from `data/fixtures/vessels.json`.

## Ingestion pipeline

Future source adapters will fetch or receive source records, normalize them,
validate them as `app.models.Vessel`, and then persist them. Every adapter must
produce the canonical fields: MMSI, name, position, speed, course, vessel type,
and observation time. The API reads canonical records and never exposes a
source-specific payload.

```text
source adapter -> normalize -> Vessel validation -> repository -> /api/v1
```

No live AIS ingestion is part of this sprint.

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
