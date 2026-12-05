"""Native Notes scripting plus verified, attachment-preserving editor insertion."""

import asyncio
import json
import os
import signal
import sys
from pathlib import Path
from .formatting import (
    render_markdown,
    paragraph_styles,
    verify_heading_styles,
    render_native_markdown,
)
import re

_lock = asyncio.Lock()
_PACKAGE = Path(__file__).parent


async def _process(command: list[str], payload: dict, timeout: int = 45) -> dict:
    process = await asyncio.create_subprocess_exec(
        *command,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )
    try:
        output, error = await asyncio.wait_for(
            process.communicate(json.dumps(payload).encode()), timeout
        )
    except (asyncio.TimeoutError, asyncio.CancelledError):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        await process.communicate()
        raise RuntimeError(
            "Notes request interrupted. A write may have completed; inspect before retrying."
        )
    if process.returncode:
        message = error.decode(errors="replace").strip()
        if "-1743" in message:
            raise RuntimeError(
                "Allow this host to control Notes in System Settings > Privacy & Security > Automation."
            )
        raise RuntimeError("Notes operation failed: " + message)
    return json.loads(output)


async def _script(action: str, **params) -> dict:
    return await _process(
        ["/usr/bin/osascript", "-l", "JavaScript", str(_PACKAGE / "notes.js")],
        {"action": action, **params},
    )


async def run_notes(action: str, **params) -> dict:
    if sys.platform != "darwin":
        raise RuntimeError("Apple Notes operations require macOS with the Notes app.")
    async with _lock:
        allow_ui = params.pop("allow_ui", True)
        rich_html = None
        paragraphs = None
        native_markdown = None
        if action == "update" and params.get("content_format") == "markdown":
            if params.get("mode") != "replace_text":
                raise ValueError("Formatted content requires replace_text and exact old_text.")
            native_markdown = render_native_markdown(params["text"])
            paragraphs = paragraph_styles(params["text"])
            rich_html, rendered_text = render_markdown(params["text"])
            params["text"] = rendered_text
        if action == "update" and params.get("mode") in ("append", "replace_text"):
            before = await _script("snapshot", note_id=params["note_id"])
            if (
                before["attachment_ids"]
                or before.get("has_rich_text")
                or params["mode"] == "replace_text"
            ):
                if not allow_ui:
                    raise ValueError(
                        "BACKGROUND: This edit requires the Notes editor. "
                        "No change was made. Retry with allow_ui=true only when window interaction is acceptable."
                    )
                # Body reimport can remove attachments and downgrade native paragraph styles.
                before = await _script(
                    "prepare_append",
                    note_id=params["note_id"],
                    expected_modified=params["expected_modified"],
                )
                if not params["text"] and params["mode"] == "append":
                    return {
                        k: v
                        for k, v in before.items()
                        if k not in ("text", "attachment_ids", "has_rich_text")
                    }
                await _process(
                    ["/usr/bin/swift", str(_PACKAGE / "editor.swift")],
                    {
                        "note_id": params["note_id"],
                        "expected_text": before["text"],
                        "markdown": native_markdown,
                        "text": params["text"],
                        "mode": params["mode"],
                        "old_text": params.get("old_text"),
                    },
                    timeout=60,
                )
                after = await _script("snapshot", note_id=params["note_id"])
                if set(after["attachment_ids"]) != set(before["attachment_ids"]):
                    raise RuntimeError(
                        "VERIFY: Attachment identity changed. Inspect the note; do not retry."
                    )
                if params["mode"] == "append" and not after["text"].rstrip().endswith(
                    params["text"].rstrip()
                ):
                    raise RuntimeError(
                        "VERIFY: Appended text was not read back. Inspect before retrying."
                    )
                if rich_html:
                    saved = await _script("read", note_id=params["note_id"], max_chars=200000)
                    verify_heading_styles(
                        saved["html"], paragraphs, before["text"].split(params["old_text"], 1)[0]
                    )
                    for tag in ("ul", "b"):
                        if "<" + tag + ">" in rich_html and not re.search(
                            r"<" + tag + r"(?:\s|>)", saved["html"]
                        ):
                            raise RuntimeError(
                                "VERIFY: Native formatting did not persist; inspect before retrying."
                            )
                result = {
                    k: v
                    for k, v in after.items()
                    if k not in ("text", "attachment_ids", "has_rich_text")
                }
                result.update(
                    edit_method="native_editor",
                    attachments_preserved=True,
                    content_format=params.get("content_format", "plain"),
                )
                return result
        return await _script(action, **params)
