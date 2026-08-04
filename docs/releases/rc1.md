# Harbor Porpoise RC1 release draft

RC1 is not yet approved. Docker startup and named-volume persistence remain
explicit release gates; see the [roadmap](../roadmap.md).

## Summary

RC1 integrates the modular dashboard, recorded AIS ingestion worker, SQLite
persistence, live vessel API, and historical replay API. Recorded captures are
the official RC1 source; receiver hardware remains behind the existing provider
abstraction for a later milestone.

## Included

- Responsive vessel dashboard with configurable viewport
- Fixture, recorded-file, source-replay, and provider-neutral live adapters
- One-pass recorded NMEA worker using the production decoder and normalizer
- SQLite latest-vessel and immutable observation tables with indexed queries
- Persistent Compose named-volume design
- Vessel, health, map configuration, and replay REST contracts
- Replay pause, resume, seek, 1×/2×/5×/10× speed, and snapshots
- JSON service logs and database-aware health
- Local simulator and recorded capture for development

## Verification

- Python 3.12.10
- Automated suite: 57 passed, one known Starlette warning
- Ruff 0.16.0: all checks passed
- `git diff --check`: passed
- Recorded worker imported three vessels into disposable SQLite
- A separate API process reopened 3 latest and 3 historical rows, demonstrating
  local process-restart persistence
- `/`, `/health`, `/health/ingestion`, `/api/v1/vessels`,
  `/api/v1/map-config`, `/api/v1/replay`, and `/api/v1/replay/vessels` returned
  HTTP 200
- Replay advanced from one to two vessels at 10× and paused at the requested
  virtual cursor
- Desktop 1366×768 and mobile 390×844 smoke tests rendered five fixture
  markers, opened details, had no horizontal overflow, and raised no page errors
- Docker commands could not run because Docker is not installed/on `PATH`

## RC1 readiness checklist

- [x] Dashboard Experience merged
- [x] Core Backend Pipeline merged
- [x] Replay Foundation merged
- [x] Automated suite, Ruff, and whitespace checks pass
- [x] Recorded capture flows through decoder, worker, SQLite, APIs, and dashboard
- [x] Replay advances without mutating latest vessel state
- [x] Configuration, schema, logging, health, desktop, and mobile regressions checked
- [x] Local, Docker, capture, replay, configuration, architecture,
  troubleshooting, and known-issue documentation prepared
- [ ] Run `docker compose config` and `docker compose up --build` on a
  Docker-capable host
- [ ] Verify named-volume data survives a real container restart
- [ ] HQ review and RC1 approval

## Remaining before v1.0

- Close both Docker validation gates and add Compose CI coverage
- Validate larger representative Puget Sound recordings
- Run persistence/replay soak and recovery testing
- Define SQLite backup and schema migration operations
- Complete accessibility and browser compatibility review
- Resolve the Starlette test-client deprecation
- Define operational log retention and diagnostics guidance
- Add a dashboard replay selector only in an approved dashboard milestone
- Integrate physical receiver hardware through the provider boundary after RC1

## Assessment

The branch is software-complete for local RC1 review with recorded AIS. Final
RC1 approval remains blocked on Docker startup and actual container-restart
persistence verification on a Docker-capable host.
