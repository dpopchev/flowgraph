"""The words around a listing of knowledge: the search it is given and the line for none listed."""

from flowgraph.criterion import said
from flowgraph.knowledge.model import make_mark, mark_name


def sought(text: str | None) -> str | None:
    """The text the list is searched for as it is given; None for no search.

    Raises EmptyPartError naming the search when the text is blank.
    """
    return None if text is None else said("search", text)


def none_listed(
    kind: str | None,
    about: str | None,
    search: str | None,
    live: bool,
    mark: str | None,
    side: str | None = None,
) -> str:
    """The one line fgraph knowledge says when its options keep no line."""
    about_it = "" if about is None else f" about {about}"
    held = "" if search is None else f" holding {search!r}"
    only = ("live " if live else "") + (f"{mark} " if mark else "") + (f"{side} " if side else "")
    return f"no {only}{kind or 'knowledge'} lines{about_it}{held} in the record\n"


def chosen_mark(mark: str | None) -> str | None:
    """The mark the list is narrowed to; None for none. Raises MarkError for any other word."""
    return None if mark is None else mark_name(make_mark(mark))
