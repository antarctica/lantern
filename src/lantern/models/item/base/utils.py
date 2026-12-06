from html import escape

from lxml import html as lhtml
from markdown import Markdown
from markdown.extensions.fenced_code import FencedBlockPreprocessor
from markdown_gfm_admonition import GfmAdmonitionExtension
from markupsafe import Markup

from lantern.lib.markdown.extensions.links import LinkifyExtension
from lantern.lib.markdown.extensions.prepend_new_line import PrependNewLineExtension
from lantern.lib.markdown.formats.plaintext import PlainTextExtension


def md_as_html(string: str, render_blocks: bool = True) -> str:
    """
    Encode string with possible Markdown as HTML.

    Renders both inline (italics) and block (tables) constructs by default. Set `render_blocks=False` to leave block
    constructs unprocessed (i.e. '# H1' remains '# H1' not '<h1>H1</h1>'), where this would be unsuitable.

    At a minimum the string will be returned as a paragraph.
    """
    if render_blocks:
        md = Markdown(
            output_format="html",
            extensions=[
                "tables",
                "admonition",
                GfmAdmonitionExtension(),
                PrependNewLineExtension(),
                LinkifyExtension(),
            ],
        )
    else:
        md = Markdown(output_format="html", extensions=[LinkifyExtension()])
        for name in ("indent", "code", "hashheader", "setextheader", "hr", "olist", "ulist", "quote", "reference"):
            md.parser.blockprocessors.deregister(name)
        # backtick fences can be mistaken for inline code spans.
        string = FencedBlockPreprocessor.FENCED_BLOCK_RE.sub(lambda match: match[0].replace("`", r"\`"), string)

    return str(Markup(md.convert(string)))  # noqa: S704


def md_as_html_unwrapped(string: str, render_blocks: bool = True) -> str:
    """
    Encode string with possible Markdown as HTML, without wrapping paragraph tags.

    Applies to outer tags only. I.e. '<div><p>...</p></div>' will not be modified.

    At a minimum returns an empty string. Supports `render_blocks` from upstream method.
    """
    doc = lhtml.fromstring(md_as_html(string=string, render_blocks=render_blocks))

    if doc.tag == "p":
        # unwrap and return contents of a single <p> tag
        inner_html = escape(doc.text or "", quote=False)
        for child in doc:
            inner_html += lhtml.tostring(child, encoding="unicode", method="html")
        inner_html += (doc.tail or "").strip()
        return inner_html

    # For non-`<p>` root elements, return as-is
    return lhtml.tostring(doc, encoding="unicode", method="html")


def md_as_plain(string: str | None) -> str:
    """Strip possible Markdown formatting from a string."""
    if string is None:
        return ""

    md = Markdown(extensions=[PlainTextExtension()])
    return md.convert(string)
