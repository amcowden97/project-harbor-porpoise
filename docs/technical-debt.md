# Harbor Porpoise technical debt

The following items are intentionally deferred from the v0.1 prototype.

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
- **SDR/AIS hardware support:** The prototype supports fixture and replay
  sources only. A future source adapter must normalize real SDR/AIS decoder
  output through the existing ingestion interface without coupling hardware
  concerns to the dashboard.

