# Backend data pipeline

## Local setup

Start the API and one-pass recorded AIS importer:

```sh
docker compose up --build
```

Compose creates a named `vessel-data` volume. The ingestion container reads
`data/recorded/ais_capture.jsonl`, decodes its NMEA AIS payloads, normalizes
positions to the canonical vessel model, and upserts the newest observation
for each MMSI into SQLite. The API starts after that import succeeds and reads
the same database at `GET /api/v1/vessels`.

Use `docker compose down` to stop the services. The named volume deliberately
survives so observations remain available after a restart. To explicitly
discard local vessel state, run `docker compose down --volumes`.

## Recorded input contract

Recorded input is JSON Lines with a capture timestamp and one raw NMEA payload:

```json
{"received_at":"2026-07-30T16:00:00Z","payload":"!AIVDM,..."}
```

The importer makes one pass through the file. It does not pace, loop, or replay
messages. Invalid JSON, timestamps, NMEA checksums, and unsupported AIS message
types are rejected without exposing raw input through the REST API.

Configure a different capture or database with environment variables:

```sh
HARBOR_PORPOISE_RECORDED_FILE=data/recorded/my_capture.jsonl
HARBOR_PORPOISE_DATABASE_URL=sqlite:///data/local.db
HARBOR_PORPOISE_LOG_LEVEL=DEBUG
```

Equivalent defaults live in `config/settings.toml`.

## Service boundaries

Both recorded-file and TCP inputs implement the provider contract and flow
through the same AIS decoder, normalizer, ingestion manager, and persistent
store. Replacing the recorded provider with a receiver therefore does not
change the database or REST API.

```text
recorded provider -> AIS decode -> canonical Vessel -> SQLite -> REST API
future receiver  --^
```

Logs from the API and ingestion worker are emitted as one JSON object per line.
`GET /health` verifies database connectivity, while `GET /health/ingestion`
reports source-safe counters and status.

