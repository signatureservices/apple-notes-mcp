"""Render a small, explicit Markdown subset as readable Notes content.

Raw HTML is escaped. No images, external resources, or executable markup.
Blank paragraphs are intentional: Notes discards most imported CSS margins.
"""

import html
import re


def render_markdown(text: str) -> tuple[str, str]:
    blocks = []
    plain = []
    in_list = False
    for line in text.splitlines():
        if not line.strip():
            continue
        heading = re.fullmatch(r"(#{1,3}) (.+)", line)
        bullet = re.fullmatch(r"[*-] (.+)", line)
        content = heading[2] if heading else bullet[1] if bullet else line
        rendered = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(content))
        plain.append(re.sub(r"\*\*(.+?)\*\*", r"\1", content))
        if in_list and not bullet:
            blocks.append("</ul>")
            in_list = False
        if bullet:
            if not in_list:
                blocks.append("<ul>")
                in_list = True
            blocks.append(f"<li>{rendered}<br><br></li>")
        else:
            tag = f"h{len(heading[1])}" if heading else "div"
            blocks.append(f"<{tag}>{rendered}</{tag}><div><br></div>")
    if in_list:
        blocks[-1] = blocks[-1].removesuffix("<br><br></li>") + "</li>"
        # End outside the list so Notes cannot turn the trailing paragraph into a bullet.
        blocks.append("</ul><div><br></div>")
    return '<html><head><meta charset="utf-8"></head><body>' + "".join(
        blocks
    ) + "</body></html>", "\n".join(plain)
