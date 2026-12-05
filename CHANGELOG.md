# Changelog

## 1.2.0

- Use native Paste as Markdown to prevent section replacements from inheriting
  surrounding paragraph styles during HTML import.
- Escape unsupported syntax before native import; preserve the documented subset.
- Check that body paragraphs do not become headings as well as checking heading levels.
- Add a five-Subheading section regression with descriptions, examples, and repeat updates.
- Require Notes’ Paste as Markdown command; do not fall back to unsafe HTML import.

## 1.1.1

- Preserve native styles when appending to formatted notes by using the native editor.
- Refuse those appends in background-only mode before any content or UI change.

## 1.1.0

- Apply native Subheading for ### headings while preserving existing paste spacing.
- Verify heading labels and levels, including repeated labels.
- Add `allow_ui=false` for updates that must not open the Notes editor.
- Limit editor discovery to window content, skipping lists and menus.

## 1.0.0 — unreleased candidate

- Local stdio Notes tools with revision checks and exact note identifiers.
- Attachment-preserving native append and selected-text replacement.
- Native formatting with readable spacing and terminal-list boundary handling.
- Public src layout, MIT license, client docs, synthetic tests, and release gates.
- Public-only platform guard and stdio-only transport. No deployment cutover.
