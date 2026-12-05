# Changelog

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
