# Contributing to Harbor Porpoise

Thanks for helping make local maritime software easier to understand and use.
Bug reports, documentation fixes, tests, and focused implementation proposals
are welcome. Please read the [Code of Conduct](CODE_OF_CONDUCT.md) first.

## Before you start

Search existing issues and open a proposal before a large change. Harbor
Porpoise is currently a prototype: keep pull requests small and preserve the
documented API and architecture. Hardware integration and new product features
belong in their roadmap milestones.

## Development setup

Use Python 3.11 or newer:

```sh
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
```

Start the app with `python -m uvicorn app.main:app --reload`, then open
<http://127.0.0.1:8000>. Detailed setup and configuration are in
[Getting started](docs/getting-started.md).

## Coding standards

- Follow the existing module boundaries and Python 3.11 type-hint style.
- Keep lines within 100 characters and satisfy the configured Ruff rules.
- Add or update tests for behavior changes; do not depend on live AIS or the network.
- Keep public API changes versioned and document compatibility implications.
- Use timezone-aware UTC timestamps and never commit credentials or private receiver data.
- Update relevant documentation and link readers to their next step.

## Pull requests

Create a topic branch, make focused commits, and complete the pull request
template. Before requesting review, run `python -m pytest`,
`python -m ruff check .`, and `git diff --check`. Add screenshots for visible UI
changes and clearly call out anything you could not verify.

For bugs, use the bug template. Security reports must follow
[SECURITY.md](SECURITY.md), not a public issue.
