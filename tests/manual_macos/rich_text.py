"""Opt-in MCP test: native formatting, spacing, and audio preservation."""

import os
import asyncio
import hashlib
import subprocess
import sys
import tempfile
import uuid
import wave
import re
from pathlib import Path
from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main():
    if os.environ.get("APPLE_NOTES_LIVE_TESTS") != "1":
        raise SystemExit(
            "Set APPLE_NOTES_LIVE_TESTS=1 to authorize synthetic Notes fixture writes."
        )
    async with Client(
        StdioTransport(
            command=sys.executable, args=["-m", "mcp_apple_notes_direct.server"], keep_alive=False
        )
    ) as c:

        async def call(name, **args):
            return (await c.call_tool(name, args)).data

        n = await call(
            "create_note",
            title="Formatting regression " + uuid.uuid4().hex,
            text="Replace this passage",
        )
        try:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d)
                with wave.open(str(p / "audio.wav"), "wb") as w:
                    w.setparams((1, 2, 8000, 8000, "NONE", "not compressed"))
                    w.writeframes(b"\0\0" * 8000)
                subprocess.run(
                    [
                        "/usr/bin/osascript",
                        "-e",
                        """on run argv
                    tell application "Notes"
                        set n to note id (item 1 of argv)
                        make new attachment at n with data POSIX file (item 2 of argv)
                        save attachment 1 of n in POSIX file (item 3 of argv)
                    end tell
                end run""",
                        n["id"],
                        str(p / "audio.wav"),
                        str(p / "before.wav"),
                    ],
                    check=True,
                    capture_output=True,
                )
                before = await call("read_note", note_id=n["id"])
                markdown = "# Meeting\n\n**Focus:** Readability.\n\n## Actions\n\n* First long item.\n* Second item with <literal> & Unicode ✓.\n\n### Actions\n\n* Confirm ownership.\n\n### Actions\n\n* Confirm timing."
                await call(
                    "update_note",
                    note_id=n["id"],
                    expected_modified=before["modified"],
                    mode="replace_text",
                    old_text="Replace this passage",
                    text=markdown,
                    content_format="markdown",
                )
                after = await call("read_note", note_id=n["id"])
                # Reformat unchanged words: do not restore clipboard before asynchronous paste.
                target = after["text"].split("\n", 1)[1].split("\ufffc", 1)[0].strip()
                await call(
                    "update_note",
                    note_id=n["id"],
                    expected_modified=after["modified"],
                    mode="replace_text",
                    old_text=target,
                    text=markdown,
                    content_format="markdown",
                )
                after = await call("read_note", note_id=n["id"])
                assert not re.search(r"<li>\s*(?:<br\s*/?>\s*)*</li>", after["html"]), (
                    "Empty list item persisted after reformatting: " + after["html"]
                )
                assert after["html"].count("<li>") == 4, "List item count changed"
                assert not re.search(r"(?m)^#|\*\*|^\* ", after["text"])
                assert (
                    "<h1" in after["html"]
                    and "<h2" in after["html"]
                    and "<ul" in after["html"]
                    and "<b>" in after["html"]
                ), after["html"]
                assert after["html"].count("<h3><b>Actions</b></h3>") == 2, (
                    "Subheading was downgraded"
                )
                assert "\n\n" in after["text"], "No paragraph spacing survived Notes import"
                assert "<literal>" in after["text"] and "Unicode ✓" in after["text"]
                assert before["attachment_count"] == after["attachment_count"]
                refused = await c.call_tool(
                    "update_note",
                    {
                        "note_id": n["id"],
                        "expected_modified": after["modified"],
                        "mode": "append",
                        "text": "Background append must not change styles",
                        "allow_ui": False,
                    },
                    raise_on_error=False,
                )
                assert refused.is_error and "BACKGROUND" in str(refused.content)
                unchanged = await call("read_note", note_id=n["id"])
                assert unchanged["html"] == after["html"]
                await call(
                    "update_note",
                    note_id=n["id"],
                    expected_modified=unchanged["modified"],
                    mode="append",
                    text="Native appended sentence",
                    allow_ui=True,
                )
                appended = await call("read_note", note_id=n["id"])
                assert appended["html"].count("<h3><b>Actions</b></h3>") == 2
                assert appended["text"].rstrip().endswith("Native appended sentence")
                subprocess.run(
                    [
                        "/usr/bin/osascript",
                        "-e",
                        """on run argv
                    tell application "Notes" to save attachment 1 of note id (item 1 of argv) in POSIX file (item 2 of argv)
                end run""",
                        n["id"],
                        str(p / "after.wav"),
                    ],
                    check=True,
                    capture_output=True,
                )
                assert (
                    hashlib.sha256((p / "before.wav").read_bytes()).digest()
                    == hashlib.sha256((p / "after.wav").read_bytes()).digest()
                )
                print(
                    "PASS: two updates, exactly four bullets, no empty list items, native formatting, spacing, Unicode and unchanged audio bytes."
                )
        finally:
            current = await call("read_note", note_id=n["id"])
            await call("delete_note", note_id=n["id"], expected_modified=current["modified"])
            print("CLEANUP: disposable fixture moved to Recently Deleted.")


if __name__ == "__main__":
    asyncio.run(main())
