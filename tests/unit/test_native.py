import asyncio
import sys
from unittest.mock import AsyncMock
import pytest
from mcp_apple_notes_direct import native


async def test_non_mac_error_before_launch(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "linux")
    launch = AsyncMock()
    monkeypatch.setattr(native, "_script", launch)
    with pytest.raises(RuntimeError, match="require macOS"):
        await native.run_notes("read", note_id="synthetic")
    launch.assert_not_called()


async def test_json_stdin_is_literal():
    payload = {"text": "`uname` $(echo not-executed) <script> 雪"}
    result = await native._process(
        [sys.executable, "-c", "import json,sys; print(json.dumps(json.load(sys.stdin)))"], payload
    )
    assert result == payload


async def test_automation_error_is_actionable():
    with pytest.raises(RuntimeError, match="Automation"):
        await native._process(
            [sys.executable, "-c", 'import sys; sys.stderr.write("denied -1743"); sys.exit(1)'], {}
        )


async def test_timeout_reaps_process(monkeypatch):
    process = AsyncMock()
    process.pid = 99999999
    process.returncode = None
    calls = 0

    async def communicate(data=None):
        nonlocal calls
        calls += 1
        if calls == 1:
            await asyncio.sleep(60)
        return b"", b""

    process.communicate.side_effect = communicate
    monkeypatch.setattr(native.asyncio, "create_subprocess_exec", AsyncMock(return_value=process))
    killed = []
    monkeypatch.setattr(native.os, "killpg", lambda pid, sig: killed.append(pid))
    with pytest.raises(RuntimeError, match="may have completed"):
        await native._process(["synthetic"], {}, timeout=0.01)
    assert killed == [process.pid]
    assert calls == 2


async def test_attachment_replace_uses_native_not_body(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "darwin")
    snapshot = {"id": "fixture", "text": "Old", "attachment_ids": ["audio"], "modified": "now"}
    script = AsyncMock(side_effect=[snapshot, snapshot, {**snapshot, "text": "New"}])
    edit = AsyncMock(return_value={"inserted": True})
    monkeypatch.setattr(native, "_script", script)
    monkeypatch.setattr(native, "_process", edit)
    result = await native.run_notes(
        "update",
        mode="replace_text",
        note_id="fixture",
        expected_modified="now",
        old_text="Old",
        text="New",
        content_format="plain",
    )
    assert result["attachments_preserved"]
    assert [call.args[0] for call in script.call_args_list] == [
        "snapshot",
        "prepare_append",
        "snapshot",
    ]
    assert edit.call_args.args[0][0] == "/usr/bin/swift"
    assert edit.call_args.args[1]["old_text"] == "Old"


async def test_changed_attachment_identity_is_failure(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "darwin")
    snapshot = {"id": "fixture", "text": "Old", "attachment_ids": ["audio"]}
    monkeypatch.setattr(
        native,
        "_script",
        AsyncMock(side_effect=[snapshot, snapshot, {**snapshot, "attachment_ids": []}]),
    )
    monkeypatch.setattr(native, "_process", AsyncMock(return_value={}))
    with pytest.raises(RuntimeError, match="Attachment identity changed"):
        await native.run_notes(
            "update",
            mode="replace_text",
            note_id="fixture",
            expected_modified="now",
            old_text="Old",
            text="New",
        )


@pytest.mark.parametrize("mode,attachments", [("append", ["audio"]), ("replace_text", [])])
async def test_background_only_refuses_editor_before_show_or_write(monkeypatch, mode, attachments):
    monkeypatch.setattr(native.sys, "platform", "darwin")
    script = AsyncMock(return_value={"attachment_ids": attachments})
    edit = AsyncMock()
    monkeypatch.setattr(native, "_script", script)
    monkeypatch.setattr(native, "_process", edit)
    with pytest.raises(ValueError, match="BACKGROUND"):
        await native.run_notes(
            "update",
            mode=mode,
            note_id="fixture",
            text="New",
            old_text="Old",
            expected_modified="now",
            allow_ui=False,
        )
    assert [c.args[0] for c in script.call_args_list] == ["snapshot"]
    edit.assert_not_called()


async def test_background_only_allows_scripted_body_replace(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "darwin")
    script = AsyncMock(return_value={"id": "fixture"})
    monkeypatch.setattr(native, "_script", script)
    await native.run_notes(
        "update",
        mode="replace",
        note_id="fixture",
        text="New",
        expected_modified="now",
        allow_ui=False,
    )
    script.assert_awaited_once_with(
        "update", mode="replace", note_id="fixture", text="New", expected_modified="now"
    )


async def test_background_append_to_formatted_note_is_refused(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "darwin")
    script = AsyncMock(return_value={"attachment_ids": [], "has_rich_text": True})
    edit = AsyncMock()
    monkeypatch.setattr(native, "_script", script)
    monkeypatch.setattr(native, "_process", edit)
    with pytest.raises(ValueError, match="BACKGROUND"):
        await native.run_notes(
            "update",
            mode="append",
            note_id="fixture",
            text="Extra",
            expected_modified="now",
            allow_ui=False,
        )
    assert [c.args[0] for c in script.call_args_list] == ["snapshot"]
    edit.assert_not_called()
