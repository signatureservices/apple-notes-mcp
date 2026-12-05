"""Opt-in test: creates only uniquely named fixtures and cleans them up."""

import os
import asyncio
import json
import sys
import uuid
from pathlib import Path
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

ROOT = Path(__file__).resolve().parents[2] / "build/reports/native"


async def main():
    if os.environ.get("APPLE_NOTES_LIVE_TESTS") != "1":
        raise SystemExit(
            "Set APPLE_NOTES_LIVE_TESTS=1 to authorize synthetic Notes fixture writes."
        )
    transport = StdioTransport(
        command=sys.executable, args=["-m", "mcp_apple_notes_direct.server"], keep_alive=False
    )
    ROOT.mkdir(parents=True, exist_ok=True)
    folders, notes, checks = [], [], []
    async with Client(transport) as client:

        async def call(tool_name, **params):
            r = await client.call_tool(tool_name, params)
            return r.data

        try:
            tools = await client.list_tools()
            (ROOT / "tools.json").write_text(
                json.dumps(
                    {"tools": [t.model_dump(mode="json", by_alias=True) for t in tools]}, indent=2
                )
            )
            assert len(tools) == 9
            checks.append("stdio initialize and nine tools")
            locations = await call("list_locations")
            assert locations["accounts"]
            checks.append("list locations")
            marker = "MCP smoke " + uuid.uuid4().hex
            a = await call("create_folder", name=marker)
            folders.append(a["id"])
            b = await call("create_folder", name=marker + " nested", parent_folder_id=a["id"])
            folders.append(b["id"])
            checks.append("create root and nested folders")
            content = (
                'Literal <script>alert("x")</script> & 雪\n$(touch /tmp/should-not-run) `uname`'
            )
            n = await call("create_note", title=marker, text=content, folder_id=a["id"])
            notes.append(n["id"])
            r = await call("read_note", note_id=n["id"])
            assert content in r["text"] and "<script>" not in r["html"]
            assert r["folder_id"] == a["id"]
            checks.append("create/read Unicode and literal HTML/shell characters")
            found = await call("search_notes", query=marker, folder_id=a["id"], limit=1)
            assert found["notes"][0]["id"] == n["id"]
            checks.append("title search and folder filter")
            short = await call("read_note", note_id=n["id"], max_chars=5)
            assert short["truncated"] and len(short["text"]) == 5
            checks.append("bounded read")
            try:
                await call(
                    "update_note",
                    note_id=n["id"],
                    expected_modified="stale",
                    text="bad",
                    mode="replace",
                )
                raise AssertionError("stale update accepted")
            except Exception as e:
                assert "CONFLICT" in str(e), str(e)
            checks.append("stale update refused")
            await call(
                "update_note",
                note_id=n["id"],
                expected_modified=r["modified"],
                text="Appended & <text>",
                mode="append",
            )
            r = await call("read_note", note_id=n["id"])
            assert content in r["text"] and "Appended & <text>" in r["text"]
            await call(
                "update_note",
                note_id=n["id"],
                expected_modified=r["modified"],
                text=marker + "\nReplacement",
                mode="replace",
            )
            r = await call("read_note", note_id=n["id"])
            assert "Replacement" in r["text"] and "Appended" not in r["text"]
            checks.append("append and replace")
            await call(
                "move_note", note_id=n["id"], folder_id=b["id"], expected_modified=r["modified"]
            )
            r = await call("read_note", note_id=n["id"])
            assert r["folder_id"] == b["id"]
            checks.append("move to nested folder")
            await call("delete_note", note_id=n["id"], expected_modified=r["modified"])
            notes.remove(n["id"])
            assert (await call("search_notes", query=marker, folder_id=b["id"]))["total"] == 0
            checks.append("delete removes note from source folder")
            for name, params in [
                ("read_note", {"note_id": "missing-mcp-fixture"}),
                ("show_note", {"note_id": "missing-mcp-fixture"}),
            ]:
                try:
                    await call(name, **params)
                    raise AssertionError("missing ID accepted")
                except Exception as e:
                    assert "NOT_FOUND" in str(e)
            checks.append("missing note and show target refused")
        finally:
            for nid in notes:
                r = await call("read_note", note_id=nid)
                await call("delete_note", note_id=nid, expected_modified=r["modified"])
            # Fixture cleanup is deliberately not exposed as an MCP tool.
            script = """function run(argv) { const app=Application('Notes');
                function find(parent,id) { for(let i=0;i<parent.folders.length;i++) { const f=parent.folders[i]; if(f.id()===id) return f; const child=find(f,id); if(child) return child; } }
                JSON.parse(argv[0]).forEach(id => { let f=app.folders.byId(id); if(!f.exists()) { f=null; for(const a of app.accounts()) { f=find(a,id); if(f) break; } }
                    if(f) { function empty(x) { if(x.notes.length) throw Error('Fixture not empty');
                        for(let i=0;i<x.folders.length;i++) { const c=x.folders[i];
                            if(!c.name().startsWith('MCP smoke ')) throw Error('Not a test fixture'); empty(c); }
                    } empty(f); app.delete(f); }
                }); return 'cleaned'; }"""
            for fid in folders:
                p = await asyncio.create_subprocess_exec(
                    "/usr/bin/osascript",
                    "-l",
                    "JavaScript",
                    "-e",
                    script,
                    json.dumps([fid]),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                out, err = await p.communicate()
                assert p.returncode == 0, err.decode()
            after = await call("list_locations")
            assert not set(folders).intersection(f["id"] for f in after["folders"])
            checks.append(
                "temporary folders removed; deleted test note may remain in Recently Deleted"
            )
    result = {
        "passed": checks,
        "limitations": [
            "show_note UI success not exercised to preserve current UI",
            "No claim of remote sync completion",
            "Timestamp checks are best-effort, not atomic across devices",
        ],
    }
    (ROOT / "live-test-report.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
