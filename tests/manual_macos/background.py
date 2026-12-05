"""Opt-in test: scripting-only edits preserve the foreground app and Notes selection."""

import asyncio
import json
import os
import subprocess
import sys
import uuid

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


def ui_state():
    front = subprocess.check_output(
        [
            "/usr/bin/swift",
            "-e",
            'import AppKit; print(NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "unknown")',
        ],
        text=True,
    ).strip()
    selection = json.loads(
        subprocess.check_output(
            [
                "/usr/bin/osascript",
                "-l",
                "JavaScript",
                "-e",
                "JSON.stringify(Application('Notes').selection().map(n=>n.id()))",
            ],
            text=True,
        )
    )
    return front, selection


async def main():
    if os.environ.get("APPLE_NOTES_LIVE_TESTS") != "1":
        raise SystemExit(
            "Set APPLE_NOTES_LIVE_TESTS=1 to authorize synthetic Notes fixture writes."
        )
    initial = ui_state()
    if initial[0] in ("com.apple.Notes", "unknown"):
        raise SystemExit("Bring another app to the foreground before this background check.")
    async with Client(
        StdioTransport(
            command=sys.executable,
            args=["-m", "mcp_apple_notes_direct.server"],
            keep_alive=False,
        )
    ) as client:

        async def call(name, **args):
            return (await client.call_tool(name, args)).data

        note = await call(
            "create_note",
            title="Background regression " + uuid.uuid4().hex,
            text="Synthetic original",
        )
        try:
            before = await call("read_note", note_id=note["id"])
            await call(
                "update_note",
                note_id=note["id"],
                expected_modified=before["modified"],
                mode="append",
                text="Synthetic appended",
                allow_ui=False,
            )
            after = await call("read_note", note_id=note["id"])
            assert "Synthetic appended" in after["text"]
            refused = await client.call_tool(
                "update_note",
                {
                    "note_id": note["id"],
                    "expected_modified": after["modified"],
                    "mode": "replace_text",
                    "old_text": "Synthetic original",
                    "text": "### Synthetic subheading",
                    "content_format": "markdown",
                    "allow_ui": False,
                },
                raise_on_error=False,
            )
            assert refused.is_error, "Editor operation was not refused"
            assert "BACKGROUND" in str(refused.content)
            unchanged = await call("read_note", note_id=note["id"])
            assert unchanged["text"] == after["text"] and unchanged["modified"] == after["modified"]
            assert ui_state() == initial, "Foreground app or Notes selection changed"
            print(
                "PASS: background append; editor edit refused without content, selection or focus changes."
            )
        finally:
            current = await call("read_note", note_id=note["id"])
            await call("delete_note", note_id=note["id"], expected_modified=current["modified"])
            print("CLEANUP: disposable fixture moved to Recently Deleted.")


if __name__ == "__main__":
    asyncio.run(main())
