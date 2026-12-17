"""The links of a page of the docs, read so a test finds one that leads nowhere (S-0348, S-0349)."""

import re
from pathlib import Path

FENCE = "```"
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6} +(.+?) *$")


def outside_fences(text: str) -> list[str]:
    """The lines of the text that stand outside a fenced block."""
    found: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced:
            found.append(line)
    return found


def slug(heading: str) -> str:
    """The anchor of a heading: lowercase, letters, digits and hyphens kept, a space a hyphen."""
    kept = "".join(c for c in heading.lower() if c.isalnum() or c in " -_")
    return kept.replace(" ", "-")


def headings(text: str) -> list[str]:
    """The text of each heading of the text outside a fence, in order."""
    found = [HEADING.match(line) for line in outside_fences(text)]
    return [m.group(1) for m in found if m is not None]


def anchors(text: str) -> list[str]:
    """The anchor of each heading of the text outside a fence.

    A host numbers the anchor of a heading that stands again: `-1` after the second, `-2` after
    the third, so a link to the second leads to `name-1`.
    """
    seen: dict[str, int] = {}
    found: list[str] = []
    for heading in headings(text):
        base = slug(heading)
        count = seen.get(base, 0)
        found.append(base if count == 0 else f"{base}-{count}")
        seen[base] = count + 1
    return found


def links(text: str) -> list[str]:
    """The target of each link of the text outside a fence, in order."""
    return [target for line in outside_fences(text) for target in LINK.findall(line)]


def leads_nowhere(page: Path, text: str) -> list[str]:
    """The links of the text that lead to no file or to no heading; a link to a host is not read.

    A target is read from the folder of the page: a path, then an anchor after `#`, which names a
    heading of the file it leads to, or of the page itself when it stands alone.
    """
    dead: list[str] = []
    for target in links(text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        name, _, anchor = target.partition("#")
        path = page if not name else page.parent / name
        if not path.is_file() or (anchor and anchor not in anchors(path.read_text("utf-8"))):
            dead.append(target)
    return dead


def dead_links(page: Path) -> list[str]:
    """The links of the page that lead nowhere, each as the page, a colon and the link."""
    text = page.read_text("utf-8")
    return [f"{page}: {target}" for target in leads_nowhere(page, text)]
