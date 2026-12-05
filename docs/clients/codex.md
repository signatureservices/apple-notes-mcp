# Codex — register a local stdio server

Complete [installation](../install.md). Replace the example executable path below
with the absolute path from your installation. Use a distinct candidate name so
an existing production connector stays registered:

```sh
codex mcp add apple-notes-candidate -- /absolute/path/to/environment/bin/apple_notes_direct
codex mcp get apple-notes-candidate --json
codex mcp list
```

Start a new Codex chat after changing the installed code or registration. Check
that `update_note` exposes `mode=replace_text` and `content_format=markdown` before
attempting formatted edits. Use [usage](../usage.md) for a synthetic acceptance
check. Registration does not authorize arbitrary note changes.

Codex stores user MCP settings in `~/.codex/config.toml`; trusted projects can
supply `.codex/config.toml`. Do not commit your real config. Desktop, CLI, and IDE
clients use the same MCP configuration. A local stdio server runs on the client's
host, not on a remote Mac. Keep the installed executable accessible there.

To remove only this candidate registration:

```sh
codex mcp remove apple-notes-candidate
```

If tools remain stale, start a new chat and inspect the registration path. Apply
[macOS permission troubleshooting](../install.md) to the actual host process.

Commands and configuration verified against [official Codex MCP documentation](https://learn.chatgpt.com/docs/extend/mcp)
and local `codex mcp --help`. No client config is changed by repository tests.
