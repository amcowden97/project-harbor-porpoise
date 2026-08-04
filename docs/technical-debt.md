# Harbor Porpoise technical debt

The following items are intentionally deferred from RC1 or require validation
before v1.0.

## Runtime and test dependencies

- **Starlette deprecation warning:** The test suite emits one
  `StarletteDeprecationWarning` because `starlette.testclient` currently uses
  the deprecated `httpx` integration. Track the upstream migration to
  `httpx2`; do not suppress the warning.
- **Docker verification:** Docker is not installed or available on the
  verification host. `docker compose config`, image build, and container
  startup remain unverified.

## Browser and map availability

- **MapLibre CDN dependency:** MapLibre JavaScript and CSS are loaded from
  unpkg. The dashboard needs browser internet access on a cold load.
- **Online basemap requirement:** The Carto/OpenStreetMap basemap style and
  tiles are remote. A network or provider failure produces the dashboard's
  degraded-state message, but no geographic context.
- **Offline tile support:** A local style, tiles, fonts, and sprites are not
  packaged. Offline basemap support should be designed before field use.

## Future data transport and sources

- **WebSocket support:** The dashboard polls the vessel API every five seconds.
  A future WebSocket transport could reduce latency and repeated full-state
  responses while preserving the repository/API boundary.
- **Physical receiver verification:** The TCP AIS boundary is covered by fake
  and local streams, but no antenna, SDR, NMEA gateway, or vessel receiver has
  been tested.
- **AIS protocol breadth:** The v0.2 decoder targets messages 1, 2, 3, 5, 18,
  and 24. Multipart type 5 is covered, but interleaved streams and all other
  multipart message families need broader recorded-feed coverage.
- **Static metadata:** Name and vessel type enrich the current public model.
  Callsign and destination are decoded but await an intentional API contract.
- **Provider hardening:** Authenticated providers, TLS configuration,
  exponential backoff with jitter, and high-volume soak testing are deferred.
- **Coverage claims:** Real Puget Sound coverage and receiver range have not
  been verified. Fixture and simulator results are not evidence of coverage.
- **Historical persistence:** Expiry hides stale live state but does not write
  or delete history. Database-backed retention remains a later milestone.
