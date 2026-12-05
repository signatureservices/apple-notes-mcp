# Contributing

Read [AGENTS.md](AGENTS.md) for routing and [architecture](docs/architecture.md) for
boundaries. Install with `uv sync --locked --group dev`. Run `uv run pytest` and
`uv run python _tools/release_check.py` before review. Native tests are opt-in.

Use synthetic data. Include a regression for behavior changes and report actual
checks, including skipped checks. Do not commit personal Notes content, local
paths, generated reports, or client settings. Source distributions must contain
both native resources. Keep schema definitions in server.py; generate snapshots.

Contributions are offered under the project's MIT license; preserve third-party
notices. Do not add Apple binaries or redistribute reverse-engineered resources.
