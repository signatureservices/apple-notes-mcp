# Claude Code — register a local stdio server

Complete [installation](../install.md). Replace the example executable path with
your absolute installed path. Choose a distinct candidate registration:

```sh
claude mcp add --transport stdio --scope user apple-notes-candidate -- /absolute/path/to/environment/bin/apple_notes_direct
claude mcp get apple-notes-candidate
claude mcp list
```

User scope makes this local server available across your projects. Local scope
limits it to the current project in your private settings. Project scope writes
shareable `.mcp.json`; do not commit a machine-specific executable path there.
Use one scope intentionally and inspect duplicate registrations if results differ.

Start a new Claude Code session, then use `/mcp` to inspect connection status.
After changing installed code, reconnect through `/mcp` or start a new session.
Confirm nine tools and the `update_note` options `replace_text` and `markdown`.
Follow [usage](../usage.md) with a synthetic note before editing existing notes.
Client tool approval and macOS Automation/Accessibility are separate permissions.

To remove the candidate user registration:

```sh
claude mcp remove --scope user apple-notes-candidate
```

The repository's `CLAUDE.md` imports `AGENTS.md` for development guidance. It does
not install or register an MCP server. A fresh stdio protocol test is not a claim
that this exact candidate has been tested inside Claude Code.

See [official Claude Code MCP documentation](https://code.claude.com/docs/en/mcp)
and [instruction-file imports](https://code.claude.com/docs/en/memory).
