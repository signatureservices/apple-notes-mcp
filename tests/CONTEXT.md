# Test contract — prove behavior without personal data

## Inputs
- Reference: `../src/mcp_apple_notes_direct/server.py`
- Reference: `../src/mcp_apple_notes_direct/native.py`
- Reference: `../docs/limitations.md`

## Process
Unit tests cover pure formatting and process failures. Protocol tests use an
in-memory mocked backend or stdio discovery; neither opens Notes. manual_macos
scripts are opt-in and use uniquely named synthetic fixtures only. Never use a
real meeting transcript as a test fixture. Importing a test must not invoke Notes.

## Outputs
Tests; ignored build/reports results from the release runner.

## Check
Run `uv run pytest`. Native checks require explicit opt-in as described in
[release instructions](../docs/release.md). Report native checks separately.
