"""The plain text of an HTML description of the tracker, pure: the text in, the text out."""

import html
import re

# A link with an href becomes its text and its url in brackets; the markup is read in this order.
_LINK = re.compile(r"<a\s[^>]*?href\s*=\s*[\"']([^\"']*)[\"'][^>]*>(.*?)</a\s*>", re.I | re.S)
# The tags that start or end a line, as Azure DevOps writes them; a p starts a paragraph.
_ITEMS = re.compile(r"<li[^>]*>", re.IGNORECASE)
_LISTS = re.compile(r"</?(?:ul|ol)\s*[^>]*>", re.IGNORECASE)
_PARAGRAPHS = re.compile(r"<p[^>]*>", re.IGNORECASE)
_BREAKS = re.compile(r"<br\s*/?>|</p\s*>|</div\s*>", re.IGNORECASE)
_TAGS = re.compile(r"<[^>]*>")
_BLANKS = re.compile(r"\n{3,}")


def taken_text(description: str) -> str:
    """The plain text of a description of the tracker: a link reads as its text and its url, a
    li as a line starting "- ", a p after a line after one blank line, br, div and the list tags
    end a line, every other tag is stripped, the entities are unescaped, each line stripped."""
    marked = _LINK.sub(lambda each: f"{each.group(2)} ({each.group(1)})", description)
    marked = _LISTS.sub("\n", _ITEMS.sub("\n- ", marked))
    marked = _BREAKS.sub("\n", _PARAGRAPHS.sub("\n\n", marked))
    text = html.unescape(_TAGS.sub("", marked))
    text = "\n".join(line.strip() for line in text.splitlines())
    return _BLANKS.sub("\n\n", text).strip("\n")
