"""The lines of a folder of text files in the listing of fgraph about TERM --domains (S-0396)."""

from flowgraph.about.domains import Home

FIRST = 10


def _list_text(name: str, items: tuple[str, ...]) -> str:
    """The name, its first ten items a line each, and the count of the rest; empty for none."""
    if not items:
        return ""
    folded = len(items) - FIRST
    return (
        f"        {name}\n"
        + "".join(f"          {one}\n" for one in items[:FIRST])
        + (f"          {folded} more {name}\n" if folded > 0 else "")
    )


def text_lines(home: Home) -> str:
    """The headings and the labels of a home with text files, empty for one that holds none."""
    if not home.text:
        return ""
    said = _list_text("headings", home.headings) + _list_text("labels", home.labels)
    return said or "        no heading and no label\n"


def text_json(home: Home) -> dict[str, object]:
    """The headings and the labels of a home, each the first ten and the count of the rest."""
    return {
        "headings": list(home.headings[:FIRST]),
        "headings_folded": max(len(home.headings) - FIRST, 0),
        "labels": list(home.labels[:FIRST]),
        "labels_folded": max(len(home.labels) - FIRST, 0),
    }
