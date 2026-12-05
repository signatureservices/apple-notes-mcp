# Documentation contract — explain setup and limits

## Inputs
- Reference: `../src/mcp_apple_notes_direct/server.py`
- Reference: `../pyproject.toml`
- Reference: `research/publication.md`

## Process
Keep installation in [install](install.md), separate client commands in
[Codex](clients/codex.md) and [Claude Code](clients/claude-code.md), and platform
limits in [limitations](limitations.md). Verify changing client commands against
primary documentation. Do not claim a package or repository is published.

## Outputs
Public Markdown with relative internal links and direct external citations.

## Check
Run `python -I _tools/links.py --skip build dist` from the root; the release runner
records its verdict under build/reports/links/check.md.
