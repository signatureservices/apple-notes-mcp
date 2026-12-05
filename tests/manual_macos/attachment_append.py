"""Opt-in native MCP regression: append without deleting an audio attachment."""

import os
import asyncio
import hashlib
import subprocess
import sys
import tempfile
import uuid
import wave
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
    ) as client:

        async def call(name, **args):
            return (await client.call_tool(name, args)).data

        created = await call(
            "create_note",
            title="MCP audio regression " + uuid.uuid4().hex,
            text="Original source text",
        )
        nid = created["id"]
        try:
            with tempfile.TemporaryDirectory(prefix="notes-attachment-test-") as directory:
                root = Path(directory)
                with wave.open(str(root / "fixture.wav"), "wb") as w:
                    w.setparams((1, 2, 8000, 8000, "NONE", "not compressed"))
                    w.writeframes(b"\0\0" * 8000)
                script = """on run argv
                    tell application "Notes"
                        set n to note id (item 1 of argv)
                        make new attachment at n with data (POSIX file (item 2 of argv))
                        save attachment 1 of n in POSIX file (item 3 of argv)
                    end tell
                end run"""
                subprocess.run(
                    [
                        "/usr/bin/osascript",
                        "-e",
                        script,
                        nid,
                        str(root / "fixture.wav"),
                        str(root / "before.wav"),
                    ],
                    check=True,
                    capture_output=True,
                )
                before = await call("read_note", note_id=nid)
                assert before["attachment_count"] > 0
                text = (
                    "\n# Meeting summary\n\n* Preserve the recording.\n* Literal <text> & Unicode ✓"
                )
                result = await call(
                    "update_note",
                    note_id=nid,
                    expected_modified=before["modified"],
                    text=text,
                    mode="append",
                )
                assert result["attachments_preserved"] and result["edit_method"] == "native_editor"
                after = await call("read_note", note_id=nid)
                assert after["attachment_count"] == before["attachment_count"]
                assert (
                    after["text"]
                    .replace("\ufffc", "")
                    .startswith(before["text"].replace("\ufffc", "").rstrip())
                )
                assert after["text"].rstrip().endswith(text.rstrip())
                replacement = "Revised meeting record ✓"
                result = await call(
                    "update_note",
                    note_id=nid,
                    expected_modified=after["modified"],
                    text=replacement,
                    mode="replace_text",
                    old_text="Original source text",
                )
                replaced = await call("read_note", note_id=nid)
                assert "Original source text" not in replaced["text"]
                assert replacement in replaced["text"] and text.strip() in replaced["text"]
                assert replaced["attachment_count"] == before["attachment_count"]
                after = replaced
                for target in ("", "\ufffc", "missing target"):
                    try:
                        await call(
                            "update_note",
                            note_id=nid,
                            expected_modified=after["modified"],
                            text="must not write",
                            mode="replace_text",
                            old_text=target,
                        )
                        raise AssertionError("Invalid target accepted")
                    except Exception as e:
                        assert "TARGET" in str(e), str(e)
                script = """on run argv
                    tell application "Notes" to save attachment 1 of note id (item 1 of argv) in POSIX file (item 2 of argv)
                end run"""
                subprocess.run(
                    ["/usr/bin/osascript", "-e", script, nid, str(root / "after.wav")],
                    check=True,
                    capture_output=True,
                )
                assert (
                    hashlib.sha256((root / "before.wav").read_bytes()).digest()
                    == hashlib.sha256((root / "after.wav").read_bytes()).digest()
                )
                for mode, revision, expected in [
                    ("replace", after["modified"], "Whole-body replacement"),
                    ("append", "stale", "CONFLICT"),
                ]:
                    try:
                        await call(
                            "update_note",
                            note_id=nid,
                            expected_modified=revision,
                            text="must not write",
                            mode=mode,
                        )
                        raise AssertionError("Guard did not reject mutation")
                    except Exception as e:
                        assert expected in str(e), str(e)
                verified = await call("read_note", note_id=nid)
                assert verified["text"] == after["text"]
                print(
                    "PASS: MCP append and exact-text replacement preserve audio bytes; invalid targets, whole-body replacement and stale writes rejected."
                )
        finally:
            current = await call("read_note", note_id=nid)
            await call("delete_note", note_id=nid, expected_modified=current["modified"])
            print("CLEANUP: fixture deleted through Notes; it may remain in Recently Deleted.")


if __name__ == "__main__":
    asyncio.run(main())
