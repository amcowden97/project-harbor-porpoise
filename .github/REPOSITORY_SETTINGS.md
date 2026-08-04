# Repository presentation checklist

These GitHub-hosted settings cannot be expressed through files in the
repository. Apply them before making the project public.

## About

- **Description:** Local-first vessel awareness dashboard for recorded AIS data
- **Website:** Leave empty until a maintained public deployment exists
- **Topics:** `ais`, `fastapi`, `maplibre`, `maritime`, `open-source`, `python`,
  `sqlite`, `vessel-tracking`
- **Social preview:** Upload `docs/assets/social-preview.png` (1280 × 640)

## Branches and merging

- Confirm `main` is the default branch before the public launch.
- Protect `main`; require a pull request and the Python 3.11/3.12 CI checks.
- Enable automatic branch deletion after merge.
- Prefer squash merging for a readable prototype history.

## Labels and milestones

Ensure the issue-template labels exist: `bug`, `enhancement`, and
`needs-triage`. Recommended additional labels are `documentation`,
`good first issue`, `help wanted`, `hardware`, `security`, and `docker`.

Use milestones named **v0.1 Prototype** (closed), **RC1 — Docker validation**
(open), and **Hardware support** (future). Do not create a project board until
there are enough active issues to justify maintaining one; the roadmap is the
current source of truth.

## Community and releases

- Enable private vulnerability reporting.
- Verify GitHub recognizes the license, conduct, contributing, security, issue,
  and pull request files.
- Publish the v0.1 notes from `docs/releases/v0.1-announcement.md` only after
  the reviewed changes are merged.
- Keep RC1 as a draft until both Docker validation gates in the roadmap close.
