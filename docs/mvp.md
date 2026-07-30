# Harbor Porpoise MVP

## Goal

The MVP provides a dependable local foundation for a maritime dashboard
centered on Bremerton, Washington. A developer can clone the repository,
run one Docker Compose command, and access a healthy API with representative
vessel data.

## Sprint 1 scope

- A FastAPI service with homepage, health, and versioned vessel endpoints
- One canonical, validated vessel schema
- Five fictional vessel fixtures near Bremerton
- TOML-based station configuration
- Repeatable Docker and local Python development workflows
- Automated tests, linting, and GitHub Actions

## Explicitly out of scope

This foundation does not implement real AIS feeds, maps, wildlife features,
authentication, notifications, or mobile support. Those capabilities belong
to later product work and must build against the versioned API and canonical
vessel model.

## Acceptance criteria

From a clean clone, `docker compose up --build` starts the service on port
8000. `/health` responds with `{"status":"ok"}`, `/api/v1/vessels` returns
five schema-valid fixture vessels, and the pytest and Ruff checks pass on
Windows and Linux.

