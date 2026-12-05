import sys
from unittest.mock import AsyncMock
import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from mcp_apple_notes_direct import server


async def test_stdio_schema_from_unrelated_directory(tmp_path):
    async with Client(
        StdioTransport(
            command=sys.executable,
            args=["-m", "mcp_apple_notes_direct.server"],
            cwd=str(tmp_path),
            keep_alive=False,
        )
    ) as c:
        tools = {t.name: t for t in await c.list_tools()}
        assert len(tools) == 9
        update = tools["update_note"].input_schema
        assert "replace_text" in update["properties"]["mode"]["enum"]
        assert "markdown" in update["properties"]["content_format"]["enum"]
        assert "expected_modified" in update["required"]
        assert tools["read_note"].annotations.read_only_hint is True
        assert tools["delete_note"].annotations.destructive_hint is True


async def test_validation_and_payload_forwarding(monkeypatch):
    backend = AsyncMock(return_value={"id": "fixture"})
    monkeypatch.setattr(server, "run_notes", backend)
    async with Client(server.mcp) as c:
        args = dict(
            note_id="fixture",
            expected_modified="now",
            text="**New**",
            mode="replace_text",
            old_text="Old",
            content_format="markdown",
        )
        assert (await c.call_tool("update_note", args)).data["id"] == "fixture"
        assert backend.call_args.kwargs["content_format"] == "markdown"
        with pytest.raises(Exception):
            await c.call_tool("update_note", {**args, "mode": "unsafe"})
        assert backend.await_count == 1


def test_http_is_not_exposed(monkeypatch):
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    with pytest.raises(SystemExit, match="Only local stdio"):
        server.main()
