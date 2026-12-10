"""The kinds of shortfall of a record and what one finds: the words the read is made of."""

from dataclasses import dataclass
from enum import StrEnum


class Kind(StrEnum):
    """The kinds of shortfall of a record against its vocabulary; one reader each (document)."""

    ITEM_ABOUT_NO_TERM = "item-about-no-term"
    TERM_NOTHING_IS_ABOUT = "term-nothing-is-about"
    STANDING_LINE_BARE = "standing-line-no-file-no-term"
    STANDING_LINE_PATH_GONE = "standing-line-path-gone"
    DOC_NO_STANDING_LINE = "doc-no-standing-line"
    TERM_NO_MODULE = "term-no-module"
    PACKAGE_NO_TERM = "package-no-term"


@dataclass(frozen=True)
class Finding:
    """One thing a kind found: its subject, its bucket (None for a term) and its title.

    A gone governed path that git moved names the path it moved to in moved_to; None is no move.
    """

    subject: str
    bucket: str | None
    title: str
    moved_to: str | None = None
