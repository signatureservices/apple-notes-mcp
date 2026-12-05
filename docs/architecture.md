# Architecture — one local process and native Notes adapters

The Python MCP server uses stdio. Tool schemas live in server.py. native.py
serializes operations within that process and exchanges JSON with fixed local
resources. notes.js calls the public Notes scripting interface through osascript.
editor.swift uses macOS Accessibility for exact selected-text changes. formatting.py
limits input to the documented subset and escapes unsupported Markdown syntax.

Plain-note appends and attachment-free body replacements use Notes scripting.
Appends to formatted notes or notes with attachments, and exact-text replacements,
use the native editor. Formatted replacement uses Notes' Paste as Markdown command
with clipboard preservation, note/selection checks, and content readback. This
imports paragraph styles together instead of relying on HTML import followed by
separate style commands. Readback checks both requested heading levels and that
body paragraphs did not become headings. Attachment identities are checked too.

The `allow_ui=false` guard rejects editor routes before `prepare_append` can show
a note. Editor discovery skips note lists, folder outlines, toolbars, and menus.
Native tests export their own synthetic audio to compare its bytes before and after.

Notes owns persistence and sync. No database writes, private framework invocation,
cloud credentials, or replacement sync engine are included. Reverse-engineering
work informed the design, but Apple executables and disassembly are not distributed.

The public candidate uses a src layout and packages notes.js and editor.swift beside
the Python modules. Resource lookup uses the installed module directory. The public
runtime rejects non-stdio transport and reports unsupported native operations on
non-macOS hosts. Protocol discovery itself can run on other operating systems.

## Migration decisions

Six runtime files were copied with hash parity before public-only edits. Synthetic
live tests were copied into manual_macos and made explicitly opt-in. Local reports,
client registrations, real note data, generated duplicate schemas, environments,
and binary-analysis artifacts were excluded. The original deployment was retained.
The public version adds packaging metadata, platform/transport guards, tests,
contracts, and release scripts. No client is automatically switched to this copy.

This is a catalog plus checked release sequence. Numbering source folders would
not encode a real execution order, so conventional Python names are retained.
See [repository contract](../CONTEXT.md) and [release](release.md).
