# Release — inspect, verify, then obtain publication approval

## 01 Inspect

Review the staged source, MIT license, NOTICE, dependency lock, and client docs.
Confirm no personal notes, user config, local absolute paths, or binary-analysis
artifacts are staged. Verify the configured remote before publication.

## 02 Verify

```sh
uv sync --locked --group dev
uv run python _tools/release_check.py
```

The runner writes pass/fail check.md files under build/reports for lint, tests,
links, ICM walk, source scan, schema export, build, metadata, wheel-install/stdio
smoke, and archive scans. A failure stops the run. It builds both formats and
installs the wheel in a separate environment, invoking it outside this checkout.
The runner never invokes Notes or publishes.

Native acceptance is separate and explicit. Use a reviewed checkout on a Mac with
a disposable Notes account and the required permissions:

```sh
APPLE_NOTES_LIVE_TESTS=1 uv run python tests/manual_macos/live_smoke.py
APPLE_NOTES_LIVE_TESTS=1 uv run python tests/manual_macos/attachment_append.py
APPLE_NOTES_LIVE_TESTS=1 uv run python tests/manual_macos/rich_text.py
APPLE_NOTES_LIVE_TESTS=1 uv run python tests/manual_macos/section_formatting.py
# Bring an app other than Notes to the foreground first.
APPLE_NOTES_LIVE_TESTS=1 uv run python tests/manual_macos/background.py
```

These scripts create/delete only their unique fixtures. Recently Deleted can retain
them; the scripts do not empty it. Record macOS version, commands, exit codes, and
whether UI cleanup succeeded. Do not run these on untrusted pull requests.
Use the same scripts with the isolated wheel environment's Python to test the
built package rather than the source installation.

Copy [release template](../_templates/release-check.md) into build/reports and record
Codex and Claude Code acceptance separately. A generic stdio pass does not establish
client-specific or remote-sync acceptance.

## 03 Publish — not automated

Stop after verification. An owner must select the remote, visibility, version/tag,
and approve the reviewed artifacts. No push, tag, registry upload, or client
cutover is part of this repository's check command. Registry naming is unclaimed.
A public Git release and a Python package release are separate decisions.
