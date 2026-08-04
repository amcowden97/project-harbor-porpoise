# Maintenance Mode

Harbor Porpoise entered Maintenance Mode after the v0.1 software prototype.
The repository remains usable and reviewable, but active feature development is
paused while the project awaits final Docker validation and access to live AIS
hardware.

## Stable prototype surface

- Canonical vessel model and `/api/v1` response envelopes
- `/health` and `/health/ingestion`
- Fixture and recorded-capture ingestion
- SQLite latest-state and observation persistence
- Historical replay REST status, control, and snapshot endpoints
- Responsive dashboard consuming backend configuration and vessel APIs
- Provider abstraction reserved for future receiver integration

Maintenance changes should preserve these contracts unless a documented
security or correctness issue requires a compatibility decision.

## Accepted maintenance work

- Reproducible defect fixes with regression tests
- Security and dependency maintenance
- Documentation, setup, accessibility, and compatibility corrections
- CI and Docker validation work that does not redesign the application
- Review and triage of sanitized recorded AIS samples

Feature proposals may be discussed, but implementation waits for an active
milestone. Historical storage redesign, new unrelated APIs, cloud deployment,
analytics, authentication, and dashboard expansion are not maintenance tasks.

## Remaining validation and future milestones

1. Run Compose build/startup on a Docker-capable host and prove named-volume
   persistence across container restart.
2. Acquire and validate live AIS receiver/antenna or SDR hardware through the
   existing provider boundary.
3. Evaluate wildlife overlays only with a defined data source and privacy model.
4. Evaluate weather/tide overlays only with reliability and attribution plans.
5. Design multi-station support without breaking the local-first deployment.

Offline maps, broader AIS coverage, operational backup/migrations, and soak
testing remain documented longer-term work rather than active commitments.

## Conditions for resuming active development

Active development resumes only when the maintainer opens a scoped milestone
with available hardware/data or a verified release blocker, names acceptance
criteria, and confirms that the work fits the architecture. Live receiver work
must integrate through the provider abstraction rather than bypassing the
decoder, canonical model, persistence, or versioned API.

Until then, the roadmap and known-issues documents are the sources of truth.

