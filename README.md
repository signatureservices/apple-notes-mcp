# Apple Notes MCP

Control Apple Notes on your Mac through a local MCP server. Read and search notes,
create notes and folders, edit text, and move or delete an exact note. Notes manages
storage and synchronization. This is an independent project, not an Apple product.

Native selected-text edits preserve attachments. Formatted replacements support
headings, bold labels, and bulleted lists with readable spacing. They do not use a
whole-body HTML rewrite. The supported markup is described in [usage](docs/usage.md).

## Setup

Source is available at [signatureservices/apple-notes-mcp](https://github.com/signatureservices/apple-notes-mcp). No package-registry release is assumed. Start with [installation](docs/install.md), then choose
[Codex](docs/clients/codex.md) or [Claude Code](docs/clients/claude-code.md).

Requires macOS, a configured Notes app, Python 3.12 or later, and Automation
permission. Native editor operations also require Accessibility permission and
Apple Command Line Tools with Swift. English Notes menus are currently required
for formatted paste. Do not run in a headless or cloud client expecting access to
another computer's Notes app.

## Development

```sh
uv sync --locked --group dev
uv run pytest
uv run python _tools/release_check.py
```

Normal checks do not access Notes. Native fixture tests require explicit opt-in;
see [release checks](docs/release.md). Never run native tests from unreviewed PRs.

## Read before editing notes

Timestamp checks are best-effort. A timed-out edit may have completed. Read back
before any retry. Locked notes are refused. Plain whole-body replacement removes
formatting and is refused when attachments exist. A local success does not prove
remote iCloud sync. See [limitations](docs/limitations.md).

[Architecture](docs/architecture.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [MIT license](LICENSE) · [Notices](NOTICE)
