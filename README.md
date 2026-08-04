# Harbor Porpoise

<p align="center">
  <img src="docs/assets/harbor-porpoise-logo.png" width="180" alt="Harbor Porpoise pixel-art logo">
</p>

<p align="center"><strong>Local-first vessel awareness for Puget Sound.</strong></p>

Harbor Porpoise is an open-source maritime dashboard for exploring vessel
positions around Bremerton, Washington. The v0.1 prototype provides a friendly,
repeatable environment for recorded AIS experiments without requiring receiver
hardware, provider credentials, or a cloud service.

> [!NOTE]
> This is a software prototype, not a navigation aid. Do not use it for
> collision avoidance, voyage planning, or safety-critical decisions.

> [!IMPORTANT]
> The project is in **Maintenance Mode** after the v0.1 prototype milestone.
> Stability, security, and documentation fixes remain welcome; active feature
> development resumes when Docker validation or live AIS hardware work is
> explicitly scheduled. See [Maintenance Mode](docs/maintenance.md).

## Why Harbor Porpoise?

AIS tooling is often tied to commercial feeds or specialist hardware. Harbor
Porpoise keeps the application boundary small and understandable: normalize
vessel observations, persist them locally, expose a versioned API, and render a
responsive map. Contributors can work with deterministic fixtures now and add
real hardware later through the existing source interface.

## Capabilities

- Interactive MapLibre vessel map with selectable markers
- Recorded NMEA AIS import and deterministic fixture data
- Historical replay clock and snapshots through the REST API
- Versioned vessel, replay, map configuration, and health endpoints
- Responsive desktop and mobile dashboard
- SQLite latest-position and observation persistence
- Docker Compose workflow (**designed but awaiting final runtime validation**)

## Screenshots

| Dashboard | Coordinate verification |
| --- | --- |
| [![Dashboard showing vessel markers](docs/screenshots/dashboard.png)](docs/screenshots/dashboard.png) | [![Exact coordinate debug markers](docs/screenshots/coordinate-debug.png)](docs/screenshots/coordinate-debug.png) |

<p align="center">
  <a href="docs/screenshots/mobile-layout.png"><img src="docs/screenshots/mobile-layout.png" width="300" alt="Harbor Porpoise mobile dashboard"></a><br>
  <em>Responsive mobile layout</em>
</p>

The replay controller is currently API-first; the disabled dashboard Replay
button is a roadmap placeholder. See [known limitations](docs/known-issues.md).

## Quick start

Requires Python 3.11+ and browser internet access for MapLibre and map tiles.

```sh
python -m venv .venv
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. API documentation is at
<http://127.0.0.1:8000/docs>.

Docker is the intended one-command path, but its final validation gate is still
open:

```sh
docker compose up --build
```

For Windows activation, recorded-capture import, configuration, and verification,
follow [Getting started](docs/getting-started.md).

## Architecture

```mermaid
flowchart LR
  F[Fixtures] --> N[Normalize and validate]
  R[Recorded AIS] --> D[AIS decoder] --> N
  H[Future receiver] -.-> D
  N --> S[(SQLite)]
  S --> A[FastAPI REST API]
  S --> P[Historical replay clock]
  P --> A
  A --> U[Responsive MapLibre UI]
```

Replay is a read-only view over stored observations and cannot change current
vessel state. Read the [architecture](docs/architecture.md) and
[backend pipeline](docs/backend-pipeline.md) for the contracts and boundaries.

## Roadmap

| Stage | Status | Scope |
| --- | --- | --- |
| v0.1 Prototype | Complete | Dashboard, fixtures, recorded AIS, replay API, SQLite, tests |
| RC1 | Pending | Docker build/startup and named-volume persistence validation |
| Hardware | Future | Physical receiver, antenna/SDR integration, real coverage validation |
| Long term | Exploring | Offline maps, broader AIS coverage, operational hardening |

See the detailed [roadmap](docs/roadmap.md) and
[v0.1 release announcement](docs/releases/v0.1-announcement.md).

## Contributing and support

New contributors can start with [CONTRIBUTING.md](CONTRIBUTING.md), then check
the [issue templates](.github/ISSUE_TEMPLATE). Please review our
[Code of Conduct](CODE_OF_CONDUCT.md) and report vulnerabilities according to
[SECURITY.md](SECURITY.md). For setup problems, see
[troubleshooting](docs/troubleshooting.md).

Harbor Porpoise is available under the [MIT License](LICENSE).
