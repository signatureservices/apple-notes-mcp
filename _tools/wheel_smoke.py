"""Run with the isolated wheel interpreter from outside the checkout."""

import asyncio
from importlib import resources
import sys
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
import mcp_apple_notes_direct


async def main():
    path = str(mcp_apple_notes_direct.__file__)
    assert "site-packages" in path, "Not importing the installed wheel"
    package = resources.files("mcp_apple_notes_direct")
    for name in ("notes.js", "editor.swift"):
        assert package.joinpath(name).read_bytes(), f"Missing resource: {name}"
    async with Client(
        StdioTransport(
            command=sys.executable, args=["-m", "mcp_apple_notes_direct.server"], keep_alive=False
        )
    ) as c:
        tools = {t.name: t for t in await c.list_tools()}
        assert len(tools) == 9
        assert (
            "markdown" in tools["update_note"].input_schema["properties"]["content_format"]["enum"]
        )
    print("PASS: installed wheel, native resources, and stdio discovery outside source tree.")


if __name__ == "__main__":
    asyncio.run(main())
