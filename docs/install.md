# Install — create a separate local environment

Install from a reviewed local checkout or wheel. Keep any existing connector
installation and registration unchanged until you choose to switch clients.
Clone the public source, then run the installation commands from its root:

```sh
git clone https://github.com/signatureservices/apple-notes-mcp.git
cd apple-notes-mcp
```

The following commands create only local files:

```sh
uv sync --locked --group dev
uv build
uv venv --python 3.12 .client-venv
uv pip install --python .client-venv/bin/python dist/mcp_apple_notes_direct-1.0.0-py3-none-any.whl
```

Add `.client-venv/` to your local exclusions or use a directory outside the checkout.
The absolute executable path is printed by:

```sh
realpath .client-venv/bin/apple_notes_direct
```

Use that absolute path in the client instructions. Do not use `~` inside a JSON or
TOML executable path; it may not expand. The server does not depend on the client's
working directory. Keep this environment in place while the client uses it.

## macOS permissions

Open Notes and configure a local or iCloud account. When macOS asks, allow the
actual client host to control Notes under System Settings → Privacy & Security →
Automation. For native editing, enable Accessibility for that host. Terminal,
Codex, and Claude Code may have separate permission identities. Install Apple's
Command Line Tools if `xcrun --find swift` fails. Do not grant Full Disk Access as a
workaround: the connector does not read the Notes database.

Only one Notes editor window should be open during native edits. Do not change the
selected note or clipboard during an update. The connector checks the note and
text selection and restores the clipboard unless a newer copy has occurred.

On a missing-permission error, fix the stated permission and re-read the note
before retrying. Do not repeatedly submit a write to diagnose permission problems.
