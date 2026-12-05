"""Opt-in regression: replace a section without inheriting surrounding styles."""

import asyncio
from html.parser import HTMLParser
import os
import sys
import uuid

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag = None
        self.parts = []
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        if tag in ("div", "h1", "h2", "h3", "li"):
            self.tag = tag
            self.parts = []

    def handle_data(self, data):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.tag == tag:
            self.paragraphs.append((tag, "".join(self.parts).strip()))
            self.tag = None


async def main():
    if os.environ.get("APPLE_NOTES_LIVE_TESTS") != "1":
        raise SystemExit(
            "Set APPLE_NOTES_LIVE_TESTS=1 to authorize synthetic Notes fixture writes."
        )
    names = ["tool-docs", "tool-drive", "tool-drive-comments", "tool-sheets", "tool-slides"]
    markdown = "## Work with files\n\n" + "".join(
        f"### {name}\n\n[Description]\n\nExample task: [Example]\n\n" for name in names
    )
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
            title="Section regression " + uuid.uuid4().hex,
            text="Outside before\nReplace section\nOutside after",
        )
        try:
            old = "Replace section"
            previous_html = None
            for attempt in range(3):
                before = await call("read_note", note_id=note["id"])
                await call(
                    "update_note",
                    note_id=note["id"],
                    expected_modified=before["modified"],
                    mode="replace_text",
                    old_text=old,
                    text=markdown,
                    content_format="markdown",
                )
                after = await call("read_note", note_id=note["id"])
                parsed = Paragraphs()
                parsed.feed(after["html"])
                assert [(t, v) for t, v in parsed.paragraphs if t in ("h1", "h2", "h3")] == [
                    ("h2", "Work with files"),
                    *[("h3", name) for name in names],
                ], "Requested heading levels did not persist"
                assert parsed.paragraphs.count(("div", "[Description]")) == 5
                assert parsed.paragraphs.count(("div", "Example task: [Example]")) == 5
                assert ("div", "Outside before") in parsed.paragraphs
                assert ("div", "Outside after") in parsed.paragraphs
                assert parsed.paragraphs.count(("div", "")) >= 10, "Paragraph spacing disappeared"
                if previous_html is not None:
                    assert after["html"] == previous_html, (
                        "Unchanged repeat changed native formatting"
                    )
                previous_html = after["html"]
                old = (
                    after["text"]
                    .split("Outside before\n", 1)[1]
                    .split("Outside after", 1)[0]
                    .strip()
                )
                print(
                    f"PASS {attempt + 1}: one Heading, five Subheadings, ten body paragraphs, preserved spacing and outside text."
                )
        finally:
            current = await call("read_note", note_id=note["id"])
            await call("delete_note", note_id=note["id"], expected_modified=current["modified"])
            print("CLEANUP: disposable fixture moved to Recently Deleted.")


if __name__ == "__main__":
    asyncio.run(main())
