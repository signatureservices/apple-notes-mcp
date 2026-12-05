"""Render a small, explicit Markdown subset as readable Notes content.

Raw HTML is escaped. No images, external resources, or executable markup.
Blank paragraphs are intentional: Notes discards most imported CSS margins.
"""

from html.parser import HTMLParser
import html
import re
import string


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


def paragraph_styles(text: str) -> list[dict]:
    """Keep paragraph order so repeated heading labels target the correct occurrence."""
    result = []
    for line in text.splitlines():
        if not line.strip():
            continue
        heading = re.fullmatch(r"(#{1,3}) (.+)", line)
        bullet = re.fullmatch(r"[*-] (.+)", line)
        content = heading[2] if heading else bullet[1] if bullet else line
        result.append(
            {
                "text": re.sub(r"\*\*(.+?)\*\*", r"\1", content),
                "level": len(heading[1]) if heading else 0,
            }
        )
    return result


class _StyledText(HTMLParser):
    """Read Notes' exported text and the heading spans without fetching resources."""

    def __init__(self):
        super().__init__()
        self.text = ""
        self.level = 0
        self.start = 0
        self.headings = []

    def handle_starttag(self, tag, attrs):
        if tag in ("div", "li", "h1", "h2", "h3", "br"):
            self.text += "\n"
        if tag in ("h1", "h2", "h3"):
            self.level = int(tag[1])
            self.start = len(self.text)

    def handle_data(self, data):
        self.text += data

    def handle_endtag(self, tag):
        if self.level and tag == f"h{self.level}":
            self.headings.append((self.start, len(self.text), self.level))
            self.level = 0
        if tag in ("div", "li", "h1", "h2", "h3"):
            self.text += "\n"


def _tokens(text: str):
    return [m for m in re.finditer(r"\S+", text.replace("\ufffc", " ")) if m[0] != "•"]


def verify_heading_styles(saved_html: str, paragraphs: list[dict], prefix_text: str = "") -> None:
    parser = _StyledText()
    parser.feed(saved_html)
    saved = _tokens(parser.text)
    cursor = len(_tokens(prefix_text))
    for paragraph in paragraphs:
        expected = _tokens(paragraph["text"])
        actual = saved[cursor : cursor + len(expected)]
        if [m[0] for m in actual] != [m[0] for m in expected]:
            raise RuntimeError(
                "VERIFY: Cannot locate the pasted paragraphs. Inspect before retrying."
            )
        if paragraph["level"] and not any(
            level == paragraph["level"]
            and actual
            and start <= actual[0].start()
            and end >= actual[-1].end()
            for start, end, level in parser.headings
        ):
            raise RuntimeError(
                "VERIFY: Requested heading styles did not persist. Inspect before retrying."
            )
        if (
            not paragraph["level"]
            and actual
            and any(
                start < actual[-1].end() and end > actual[0].start()
                for start, end, _ in parser.headings
            )
        ):
            raise RuntimeError("VERIFY: Body text became a heading. Inspect before retrying.")
        cursor += len(expected)


def render_native_markdown(text: str) -> str:
    """Escape unsupported syntax before sending our subset to Notes' native importer."""

    def escape(value):
        return "".join("\\" + c if c in string.punctuation else c for c in value)

    blocks = []
    for line in text.splitlines():
        if not line.strip():
            continue
        heading = re.fullmatch(r"(#{1,3}) (.+)", line)
        bullet = re.fullmatch(r"[*-] (.+)", line)
        content = heading[2] if heading else bullet[1] if bullet else line
        parts = re.split(r"(\*\*.+?\*\*)", content)
        rendered = "".join(
            "**" + escape(part[2:-2]) + "**"
            if part.startswith("**") and part.endswith("**") and len(part) > 4
            else escape(part)
            for part in parts
        )
        prefix = heading[1] + " " if heading else "* " if bullet else ""
        blocks.append(prefix + rendered)
    return "\n\n".join(blocks) + "\n"
