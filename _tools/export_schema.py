"""Export schemas without invoking any Notes operations."""

import asyncio
import json
from pathlib import Path
from fastmcp import Client
from mcp_apple_notes_direct.server import mcp


async def main():
    async with Client(mcp) as client:
        tools = [tool.model_dump(mode="json", by_alias=True) for tool in await client.list_tools()]
    output = Path("build/schema.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"tools": tools}, indent=2) + "\n")
    assert len(tools) == 9
    print("Exported nine tool schemas.")


if __name__ == "__main__":
    asyncio.run(main())
