# Harbor Porpoise RC1 known issues

- Docker Compose build/startup and named-volume restart persistence were not
  executed on the integration host because Docker is unavailable.
- The dashboard consumes current vessels. Historical replay controls and
  snapshots are available through REST but do not yet have a dashboard mode
  selector; that is post-RC1 dashboard feature work.
- MapLibre code and basemap tiles require browser internet access; offline tiles
  are not packaged.
- The suite emits a Starlette `TestClient` deprecation warning pending an
  upstream-compatible migration.
- SQLite targets a local single-worker deployment. Concurrent multi-writer and
  high-volume soak behavior is unverified.
- Replay state is process-local. API restart resets cursor, pause state, and
  speed, but persisted observations remain.
- Physical receiver/RTL-SDR integration and real Puget Sound coverage are not
  verified and are outside RC1.
- AIS message coverage remains limited to the types in the live AIS guide.

For milestone ownership and sequencing, see the [roadmap](roadmap.md). If a
limitation affects your setup, follow [troubleshooting](troubleshooting.md)
before filing a bug.
