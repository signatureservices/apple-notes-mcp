from html.parser import HTMLParser
from mcp_apple_notes_direct.formatting import render_markdown


class Shape(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.items = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.current = ""
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "li":
            self.items.append(self.current)
            self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.current += data


def test_terminal_list_is_closed_outside_list():
    html, plain = render_markdown("# Review\n\n* First ✓\n* Second **bold**")
    parser = Shape()
    parser.feed(html)
    assert parser.items == ["First ✓", "Second bold"]
    assert '<meta charset="utf-8">' in html
    assert html.endswith("</li></ul><div><br></div></body></html>")
    assert plain == "Review\nFirst ✓\nSecond bold"


def test_escape_raw_html_and_keep_unicode():
    html, plain = render_markdown("**Focus:** <script> & 雪")
    assert "<script>" not in html
    assert "&lt;script&gt; &amp;" in html
    assert "<b>Focus:</b>" in html
    assert plain == "Focus: <script> & 雪"


def test_section_breaks_and_list_transition():
    html, plain = render_markdown("* Item\n\n## Next\n\nBody")
    assert "</ul><h2>Next</h2><div><br></div>" in html
    assert plain == "Item\nNext\nBody"


def test_heading_styles_are_scoped_to_inserted_passage():
    import pytest
    from mcp_apple_notes_direct.formatting import paragraph_styles, verify_heading_styles

    plan = paragraph_styles("## Same\n### **Same**\nBody\n### Same")
    assert [p["level"] for p in plan] == [2, 3, 0, 3]
    outside = "<h3>Same</h3>"
    wrong = "<h2>Same</h2><h3>Same</h3><div>Body</div><h2>Same</h2>"
    with pytest.raises(RuntimeError, match="heading styles"):
        verify_heading_styles(outside + wrong + outside, plan, "Same\n")
    correct = "<h2>Same</h2><h3><b>Same</b></h3><div>Body</div><h3>Same</h3>"
    verify_heading_styles(outside + correct + outside, plan, "Same\n")


def test_native_markdown_keeps_unsupported_syntax_literal():
    from mcp_apple_notes_direct.formatting import render_native_markdown

    result = render_native_markdown("### tool-drive\n\n[Description] <literal>\n\n* **Bold** & 雪")
    assert result == "### tool\\-drive\n\n\\[Description\\] \\<literal\\>\n\n* **Bold** \\& 雪\n"


def test_body_promotion_is_rejected():
    import pytest
    from mcp_apple_notes_direct.formatting import paragraph_styles, verify_heading_styles

    plan = paragraph_styles("### Skill\nDescription")
    with pytest.raises(RuntimeError, match="Body text became a heading"):
        verify_heading_styles("<h3>Skill</h3><h2>Description</h2>", plan)
