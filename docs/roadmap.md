# Roadmap

Harbor Porpoise advances through evidence-based milestones. Dates are not
promised; a stage closes when its verification gates are satisfied.

## Current status — Maintenance Mode

The v0.1 software prototype is complete and active feature development is
paused. Maintenance accepts reproducible defect, security, dependency, and
documentation fixes that preserve the published API and architecture. See
[Maintenance Mode](maintenance.md) for stability promises and resume criteria.

## v0.1 prototype — complete

The local prototype includes the responsive vessel dashboard, deterministic
fixtures, recorded AIS ingestion, SQLite persistence, historical replay REST
API, automated tests, and developer documentation. It demonstrates the
software boundaries without claiming production or navigation readiness.

## RC1 — awaiting Docker validation

RC1 requires a successful Compose configuration/build/startup run and proof
that the named SQLite volume survives an actual container restart. Remaining
readiness work also includes accessibility and browser review. Track current
constraints in [Known issues](known-issues.md).

## Future hardware support

A physical receiver, antenna or SDR, and NMEA gateway will connect through the
existing provider boundary. This phase must validate real Puget Sound coverage,
transport security, reconnect behavior, and representative recordings. It does
not require changes to the canonical vessel API.

## Long-term direction

- Docker validation and Compose CI
- Live AIS hardware integration through the provider abstraction
- Wildlife overlays
- Weather and tide overlays
- Multi-station configuration and operation
- Offline or self-hosted map assets for field use
- Broader AIS message and multipart-stream coverage
- Retention, backup, migrations, and operational diagnostics
- Higher-volume soak testing and multi-process replay coordination
- Carefully scoped dashboard replay controls and accessibility improvements

See [Architecture](architecture.md) for design constraints and
[Contributing](../CONTRIBUTING.md) before proposing roadmap work.
