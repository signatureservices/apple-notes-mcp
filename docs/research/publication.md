# Publication references — sources and evidence limits

Reviewed 2026-12-05. These sources support the layout and client examples; they do
not certify this application's behavior or grant rights to Apple software.

- [Python src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/):
  separates repository files from installed package imports.
- [uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/): lock source
  dependencies while excluding local environments.
- [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp): local stdio registration.
- [Claude Code MCP](https://code.claude.com/docs/en/mcp): stdio and config scopes.
- [Claude instructions](https://code.claude.com/docs/en/memory): instruction imports.
- [ICM method](https://arxiv.org/abs/2603.16021): small catalogs, contracts, and checks.
- [Apple scripting](https://developer.apple.com/library/archive/documentation/LanguagesUtilities/Conceptual/MacAutomationScriptingGuide/HowMacScriptingWorks.html):
  application scripting through Apple events.

Runtime code is project code developed with coding-agent assistance. The ICM helper
and template-derived routing retain their attribution in [NOTICE](../../NOTICE).
Python dependencies are resolved in uv.lock; they retain their own licenses and
are not vendored. No Apple binary or private note fixture is included.
