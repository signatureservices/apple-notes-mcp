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
are not implemented. Use concise sections and spaced bullets. Notes may normalize
third-level headings to its second-level heading style. Plain mode inserts literal
text. Do not send Markdown in plain mode expecting rendered formatting.

When replacing a transcript with a summary, replace that exact passage; do not
append unless the user wants both. Preserve a title, date, recording, or other text
outside the selected passage. Formatted terminal replacements may include trailing
paragraph separators to avoid retaining an empty list item, but never an attachment.

## Synthetic client check

Ask the client to create a uniquely named test note, read it, replace its text with
a short heading and two bullets using native formatting, then repeat the same edit.
Verify two bullets with no empty third item. Delete only the exact fixture ID after
reading its latest timestamp. Deletion may leave the fixture in Recently Deleted.
For audio preservation, use the opt-in fixture tests in [release](release.md).
