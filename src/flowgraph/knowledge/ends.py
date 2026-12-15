"""The words a view ends the text of a knowledge line with: mark, terms, files, successors."""

from collections.abc import Sequence


def mark_text(mark: str) -> str:
    """The mark as a view ends the text of a line with it; empty for none."""
    return f"  ({mark})" if mark else ""


# The two sides a line may be placed on, the words of the side of a term.
SIDES = ("project", "process")


def side_text(side: str) -> str:
    """The side as a view ends the text of a line with it, right after its mark; empty for none."""
    return f"  (side {side})" if side else ""


def about_text(about: Sequence[str]) -> str:
    """The terms a line is about as a view ends the line with them; empty for none."""
    return f"  (about {', '.join(about)})" if about else ""


def governs_text(governs: Sequence[str]) -> str:
    """The files a line governs as a view ends the line with them; empty for none."""
    return f"  (governs {', '.join(governs)})" if governs else ""


def superseded_text(refs: Sequence[str]) -> str:
    """The refs of the lines that supersede a line as a view ends it with them; empty for none."""
    return f"  (superseded by {', '.join(refs)})" if refs else ""
