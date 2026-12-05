# Limitations — local edits are not sync guarantees

- Native operations require macOS, Notes, and host-specific permissions. Formatted
  paste requires Notes’ Edit > Paste as Markdown command, English menus, and Swift. Only one Notes editor is supported.
- Editor edits are interactive, not headless. `allow_ui=false` refuses them before
  opening the editor. Background scripting still requires a logged-in macOS session.
- A shared or remotely edited note can change between checks. Modified timestamps
  are not atomic concurrency control and may have limited precision. Locks are
  per server process; multiple clients do not share a global transaction lock.
- A timeout or verification error may occur after a write. Inspect before retrying.
- Locked notes are refused. Attachment-note whole-body replacement is refused.
  Plain replacement removes rich formatting. This is not a backup tool.
- Formatting supports only the documented subset. Imported heading levels can be
  normalized by Notes. Heading levels and body paragraphs are verified after native
  Markdown import. There is no fallback to HTML paste when the native command is absent.
  Native formatting can normalize whitespace at the edit edge.
- Attachment identities are checked after native edits. Byte hashes are verified
  by fixture tests, not automatically for every production update.
- Search is title-only; account/folder traversal and pagination have practical
  limits. Same-account move only. No automatic recovery or sync-conflict resolution.
- Local success does not prove remote iCloud sync, recording playback, or another
  device's state. Do not infer those from the tests.
- The protocol is client-neutral, but Codex and Claude Code acceptance must be
  reported separately. Hosted CI does not authorize access to personal Notes.
