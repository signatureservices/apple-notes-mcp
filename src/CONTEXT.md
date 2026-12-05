# Source contract — maintain runtime behavior

## Inputs
- Reference: `../pyproject.toml`
- Reference: `../docs/architecture.md`
- Reference: `../docs/limitations.md`

## Process
Edit the package under src. server.py owns tool schemas; native.py owns process
and mutation routing; notes.js owns OSA calls; editor.swift owns selected native
text edits; formatting.py owns the supported markup subset and native-import escaping. Never write a Notes
database or whole-body HTML for notes with attachments. Do not load private notes.

## Outputs
Package source and associated regression tests.

## Check
Run `uv run pytest` and `uv run python _tools/release_check.py` from the root.
The release runner writes gate verdicts under build/reports.
