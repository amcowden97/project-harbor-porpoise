# Live AIS development

Harbor Porpoise v0.2 can ingest newline-delimited NMEA AIS records from a local
TCP feed. Fixture mode remains the checked-in default, so no receiver,
credentials, or network service is required to run the repository.

## Architecture

`TcpAisProvider` owns connection, line framing, reconnects, and transport
health. `LiveAisSource` owns AIS decoding, static metadata enrichment, regional
filtering, and conversion into the existing canonical `Vessel`. The existing
`IngestionManager` and `LatestVesselStore` own lifecycle, ordering, expiry, and
current state. The dashboard continues to poll only `GET /api/v1/vessels`.

```text
TCP NMEA feed -> provider -> AIS decoder -> live source -> manager -> latest store -> API
```

The decoder is deliberately dependency-free and supports position reports 1,
2, 3, and 18 plus static data reports 5 and 24. It validates NMEA checksums,
assembles sequenced multipart records, rejects AIS unavailable coordinates,
uses the AIS UTC-second field to order delayed reports within adjacent minutes,
and never exposes decoder-native records through the API. This limited decoder
avoids adding a broad protocol dependency for the v0.2 proof of concept.

## Configuration

Set `ingestion.source = "live"` in `config/settings.toml` for local live
development. Restore it to `"fixture"` before committing.

```toml
[ingestion]
source = "live"
vessel_expiry_seconds = 900
reconnect_seconds = 10

[ingestion.live]
provider = "tcp"
host = "127.0.0.1"
port = 10110
max_line_bytes = 1024

[ingestion.region]
enabled = true
min_latitude = 46.8
max_latitude = 49.1
min_longitude = -124.0
max_longitude = -121.5
```

Environment overrides are available for
`HARBOR_PORPOISE_INGESTION_SOURCE`,
`HARBOR_PORPOISE_REPLAY_SPEED`, `HARBOR_PORPOISE_REPLAY_LOOP`,
`HARBOR_PORPOISE_VESSEL_EXPIRY_SECONDS`,
`HARBOR_PORPOISE_RECONNECT_SECONDS`,
`HARBOR_PORPOISE_LIVE_PROVIDER`, `HARBOR_PORPOISE_LIVE_HOST`,
`HARBOR_PORPOISE_LIVE_PORT`, `HARBOR_PORPOISE_REGION_ENABLED`, and each
regional bound using the `HARBOR_PORPOISE_REGION_(MIN|MAX)_(LATITUDE|LONGITUDE)`
pattern. Environment values are read at process startup.

## Local simulator

Start the application in live mode, then run:

```powershell
& "C:\Users\Andrew Cowden\Workspaces\.tools\python312\tools\python.exe" `
  scripts/simulate_ais_tcp.py
```

The simulator listens on `127.0.0.1:10110`, sends a pair from a sequence of
checksum-valid, increasingly timestamped positions, and closes the connection.
The provider reconnects after `reconnect_seconds`; repeated connections
demonstrate reconnect and marker updates. Use `--port` and `--interval` to
change its local behavior.

## Ordering, expiry, and filtering

Newer observations replace current state. Exact duplicates, conflicting
equal-timestamp positions, and older observations are rejected. Equal-time
static metadata enrichment is accepted without changing the position.
Out-of-order rejections are counted in ingestion health.

Live vessels older than `vessel_expiry_seconds` are omitted from API results.
The in-memory observation remains available internally; this sprint does not
create or delete historical persistence. Fixture and replay modes do not
expire, preserving deterministic development behavior.

When regional filtering is enabled, valid positions outside the configured
Puget Sound bounding box are ignored and counted separately. Coordinate
validation always runs, even when filtering is disabled. No route snapping or
position adjustment occurs.

## Health and shutdown

`GET /health` remains unchanged. `GET /health/ingestion` adds live fields:
`source`, `provider`, `connection_state`, `connected_since`,
`last_message_at`, `last_position_accepted_at`, `messages_received`,
`positions_accepted`, `malformed_messages`, `out_of_order_rejections`,
`region_rejections`, `reconnect_count`, `active_vessel_count`,
`last_connection_error`, and `last_error`.

Connection failures place the provider in `degraded` state and retry at a
fixed, bounded interval. Application shutdown closes the TCP writer and
cancels ingestion cleanly. Health never contains the configured host, port,
credentials, or authenticated URLs.

## Security and limitations

Bind the simulator or receiver only to an appropriate trusted interface.
Unencrypted TCP does not authenticate or protect AIS data in transit; use a
local network boundary or a secured tunnel where necessary. Do not commit
private receiver addresses or provider credentials.

Physical receivers, authenticated providers, real Puget Sound coverage,
large-volume performance, complete AIS message coverage, persistent history,
and production-grade exponential backoff remain unverified. Static callsign
and destination data are decoded but intentionally do not enter the current
public vessel schema.
