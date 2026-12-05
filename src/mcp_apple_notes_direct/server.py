"""Apple Notes MCP. Notes owns storage and synchronization."""

import os
from typing import Annotated, Literal
from fastmcp import FastMCP
from pydantic import Field
from .native import run_notes

mcp = FastMCP("apple_notes_direct")
Id = Annotated[
    str,
    Field(min_length=1, max_length=2048, description="Exact identifier returned by a Notes tool."),
]
Revision = Annotated[
    str,
    Field(
        min_length=1,
        description="Exact modified timestamp from the most recent read_note response; stale values are rejected.",
    ),
]
Text = Annotated[
    str,
    Field(max_length=200000, description="Plain text. HTML characters are escaped, not executed."),
]
READ = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True}
DESTRUCTIVE = {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": True}


@mcp.tool(annotations=READ)
async def list_locations() -> dict:
    """List Notes accounts and folders with IDs and parent IDs. Use these IDs to choose destinations."""
    return await run_notes("locations")


@mcp.tool(annotations=READ)
async def search_notes(
    query: Annotated[
        str,
        Field(
            max_length=1000, description="Case-insensitive title substring; empty lists all titles."
        ),
    ] = "",
    folder_id: Annotated[
        str | None, Field(description="Folder ID to search, or null for all notes.")
    ] = None,
    offset: Annotated[
        int, Field(ge=0, description="Match offset from next_offset in the previous response.")
    ] = 0,
    limit: Annotated[
        int, Field(ge=1, le=100, description="Maximum number of titles to return.")
    ] = 30,
) -> dict:
    """Search note titles and return IDs with pagination. Does not search note bodies or expose their contents."""
    return await run_notes("search", query=query, folder_id=folder_id, offset=offset, limit=limit)


@mcp.tool(annotations=READ)
async def read_note(
    note_id: Id,
    max_chars: Annotated[
        int,
        Field(
            ge=1,
            le=200000,
            description="Maximum characters each for text and HTML; response flags truncation.",
        ),
    ] = 30000,
) -> dict:
    """Read one note's text, HTML, timestamp and attachment count. Locked notes are refused; HTML is not a lossless backup."""
    return await run_notes("read", note_id=note_id, max_chars=max_chars)


@mcp.tool(annotations=WRITE)
async def create_note(
    title: Annotated[
        str, Field(min_length=1, max_length=500, description="First line of the new note.")
    ],
    text: Text = "",
    folder_id: Annotated[
        str | None,
        Field(description="Destination folder ID; null uses the default account folder."),
    ] = None,
) -> dict:
    """Create a plain-text note and return its ID and timestamp. Retrying creates another note; sync remains managed by Notes."""
    if "\n" in title or "\r" in title:
        raise ValueError("Title must be one line.")
    return await run_notes("create", title=title, text=text, folder_id=folder_id)


@mcp.tool(annotations=DESTRUCTIVE)
async def update_note(
    note_id: Id,
    expected_modified: Revision,
    text: Text,
    mode: Annotated[
        Literal["append", "replace", "replace_text"],
        Field(
            description="append adds text; replace rewrites an attachment-free body; replace_text replaces one exact old_text match while preserving attachments."
        ),
    ],
    content_format: Annotated[
        Literal["plain", "markdown"],
        Field(
            description="Use markdown for native Notes headings, bold labels, bullets and readable spacing. Requires Notes Edit > Paste as Markdown. Maps # to Title, ## to Heading, ### to Subheading. Supports **bold**, and * or - bullets; raw HTML is escaped. Only supported with replace_text."
        ),
    ] = "plain",
    allow_ui: Annotated[
        bool,
        Field(
            description="Set false for background-only operations: refuse edits that require opening the Notes editor before changing the note. Defaults to true."
        ),
    ] = True,
    old_text: Annotated[
        str | None,
        Field(
            description="Required for replace_text: exact, unique text to replace, excluding attachment markers."
        ),
    ] = None,
) -> dict:
    """Append text or replace an attachment-free body after a timestamp check. Appends to notes with attachments or rich formatting use the native editor and require macOS Accessibility and Swift. Use replace_text with old_text to replace a transcript and preserve audio. Locked notes and whole-body attachment replacement are refused."""
    return await run_notes(
        "update",
        note_id=note_id,
        expected_modified=expected_modified,
        text=text,
        mode=mode,
        old_text=old_text,
        content_format=content_format,
        allow_ui=allow_ui,
    )


@mcp.tool(annotations=DESTRUCTIVE)
async def move_note(note_id: Id, folder_id: Id, expected_modified: Revision) -> dict:
    """Move one note to a folder in the same account after a timestamp check. Cross-account moves are refused."""
    return await run_notes(
        "move", note_id=note_id, folder_id=folder_id, expected_modified=expected_modified
    )


@mcp.tool(annotations=DESTRUCTIVE)
async def delete_note(note_id: Id, expected_modified: Revision) -> dict:
    """Delete one explicitly selected note through Notes after a timestamp check. Recovery behavior depends on the account."""
    return await run_notes("delete", note_id=note_id, expected_modified=expected_modified)


@mcp.tool(annotations=WRITE)
async def create_folder(
    name: Annotated[
        str,
        Field(
            min_length=1,
            max_length=500,
            description="Name of the new folder; duplicates in the parent are refused.",
        ),
    ],
    account_id: Annotated[
        str | None, Field(description="Parent account ID; omit to use the default account.")
    ] = None,
    parent_folder_id: Annotated[
        str | None,
        Field(
            description="Parent folder ID for a nested folder; mutually exclusive with account_id."
        ),
    ] = None,
) -> dict:
    """Create a folder in an account or within another folder. Returns its ID for create_note or move_note."""
    if account_id and parent_folder_id:
        raise ValueError("Choose account_id or parent_folder_id, not both.")
    return await run_notes(
        "create_folder", name=name, account_id=account_id, parent_folder_id=parent_folder_id
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False})
async def show_note(note_id: Id) -> dict:
    """Open a selected note in the Notes interface and bring Notes to the front. Does not modify its content."""
    return await run_notes("show", note_id=note_id)


def main() -> None:
    if os.environ.get("MCP_TRANSPORT", "stdio") != "stdio":
        raise SystemExit("Only local stdio transport is supported.")
    mcp.run()


if __name__ == "__main__":
    main()
