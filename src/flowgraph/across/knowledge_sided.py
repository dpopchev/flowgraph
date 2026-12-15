"""The side a listing of knowledge keeps: the lines of one side, or the lines placed on no side.

A line of no side is in neither side's list; --unplaced lists those alone. The two options that
pick a side are refused together before any line is read.
"""


class UnplacedSideError(ValueError):
    """--unplaced given with --side: the lines placed on no side are listed alone, not with one."""


def chosen_side(side: str | None, unplaced: bool) -> str | None:
    """The side the list keeps; None for none. Raises UnplacedSideError when both are given."""
    if unplaced and side is not None:
        raise UnplacedSideError("--unplaced is listed alone: not with --side, which lists one side")
    return side


def kept_side(line_side: str, side: str | None, unplaced: bool) -> bool:
    """Whether a line of that side is kept: those of none for unplaced, else those of the side."""
    if unplaced:
        return line_side == ""
    return side is None or line_side == side


def side_word(side: str | None, unplaced: bool) -> str | None:
    """The word the none line names for the side: unplaced, the side, or None for none."""
    return "unplaced" if unplaced else side
