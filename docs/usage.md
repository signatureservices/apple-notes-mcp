# Usage — read, target, edit, verify

1. Discover accounts/folders with `list_locations` and exact note IDs with
   `search_notes`. Search matches titles only. Do not assume results are sorted by
   modification date. Do not select a test fixture as the user's latest note.
2. Call `read_note` and retain the exact `modified` timestamp. If text is truncated,
   request enough content before selecting a replacement range.
3. Use `update_note` with `mode="replace_text"`, a unique exact `old_text` passage,
   the new `text`, and the fresh `expected_modified` value. Never include attachment
   markers in old_text. Choose `content_format="markdown"` for native formatting.
4. Read back and verify the intended content, format, and attachment count.

Supported markup is # through ### headings, **bold**, and * or - bullet lines.
Raw HTML is escaped; images, tables, links, nested lists, and full Markdown syntax
are not implemented. Use concise sections and spaced bullets. # creates Title,
## creates Heading, and ### creates native Subheading. Notes imports the paragraph styles through Paste as Markdown. The connector checks
heading levels and confirms that body paragraphs remain outside headings.
Plain mode inserts literal text. Do not send Markdown in plain mode expecting rendered formatting.

When replacing a transcript with a summary, replace that exact passage; do not
append unless the user wants both. Preserve a title, date, recording, or other text
outside the selected passage. Formatted terminal replacements may include trailing
paragraph separators at note end. Separators before attachments are retained to
keep their paragraph style separate from the inserted content.

## Synthetic client check

Ask the client to create a uniquely named test note, read it, replace its text with
a short heading and two bullets using native formatting, then repeat the same edit.
Verify two bullets with no empty third item. Delete only the exact fixture ID after
reading its latest timestamp. Deletion may leave the fixture in Recently Deleted.
For audio preservation, use the opt-in fixture tests in [release](release.md).

## Background operations

Reads, searches, folder operations, note creation, moves, deletes, and ordinary
plain-note append and attachment-free body replacement use Notes scripting without activating
its window. Notes must be installed and may launch in the background; macOS can
still display an initial permission prompt.

Set `allow_ui=false` on `update_note` to require a scripting-only edit. Exact text
replacement and appending to notes with attachments or rich formatting are refused before opening
the editor or changing content. This prevents an agent from silently bringing
Notes forward. It does not convert an editor operation into a background operation.

With the default `allow_ui=true`, editor edits can bring Notes forward, select
text, and temporarily use the clipboard. Do not type or change Notes selection
while such an edit runs. The connector preserves clipboard contents unless the
user copies something newer during the operation.
