import pytest

from lantern.models.item.base.utils import md_as_html, md_as_html_unwrapped, md_as_plain


class TestMdAsHtml:
    """Test _md_as_html util function."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("x\n\nx", "<p>x</p>\n<p>x</p>"),
            ("_x_", "<p><em>x</em></p>"),
            ("https://example.com", '<p><a href="https://example.com" rel="nofollow">https://example.com</a></p>'),
            ("x\n* x", "<p>x</p>\n<ul>\n<li>x</li>\n</ul>"),
            ("> [!NOTE]\n> x", '<div class="admonition note">\n<p class="admonition-title">Note</p>\n<p>x</p>\n</div>'),
        ],
    )
    def test_md_as_html(self, value: str, expected: str):
        """Can convert Markdown to HTML with extensions."""
        assert md_as_html(value) == expected

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("# _H1_", "<p># <em>H1</em></p>"),  # without a heading
            ("---", "<p>---</p>"),  # without a horizontal rule
            ("x\n* _x_", "<p>x\n* <em>x</em></p>"),  # without an unordered list
            ("1. x\n2. y", "<p>1. x\n2. y</p>"),  # without an ordered list
            ("    x", "<p>x</p>"),  # without a whitespace code block
            ("```python\nx\n```", "<p>```python\nx\n```</p>"),  # without a fenced code block
            ("| x |\n| - |\n| y |", "<p>| x |\n| - |\n| y |</p>"),  # without a table
            ("> x", "<p>&gt; x</p>"),  # without a blockquote
            ("!!! note\n    x", "<p>!!! note\n    x</p>"),  # without an admonition
            ("> [!NOTE]\n> x", "<p>&gt; [!NOTE]\n&gt; x</p>"),  # without an admonition
            (
                "![alt](https://example.com/image.png",
                '<p>![alt](<a href="https://example.com/image.png" rel="nofollow">https://example.com/image.png</a></p>',
            ),  # WITHOUT an image
            ("`x`", "<p><code>x</code></p>"),  # WITH inline code
            (
                "https://example.com",
                '<p><a href="https://example.com" rel="nofollow">https://example.com</a></p>',  # WITH link(ify)
            ),
        ],
    )
    def test_md_as_html_inline_only(self, value: str, expected: str):
        """Can render inline formatting without interpreting block constructs."""
        assert md_as_html(value, render_blocks=False) == expected

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("_x_", "<em>x</em>"),
            ("x\n\nx", "<div><p>x</p>\n<p>x</p></div>"),
            ("> [!NOTE]\n> x", '<div class="admonition note">\n<p class="admonition-title">Note</p>\n<p>x</p>\n</div>'),
        ],
    )
    def test_md_as_html_unwrapped(self, value: str, expected: str):
        """Can convert Markdown to HTML without wrapping p tags."""
        assert md_as_html_unwrapped(value) == expected


class TestMdAsPlain:
    """Test _md_as_plain util function."""

    @pytest.mark.parametrize(("value", "expected"), [("_x_", "x"), (None, "")])
    def test_md_as_plain(self, value: str | None, expected: str):
        """Can convert Markdown to plain text."""
        assert md_as_plain(value) == expected
