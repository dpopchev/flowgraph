"""The kinds of shortfall of a record and what one finds: the words the read is made of."""

from dataclasses import dataclass
from enum import StrEnum


class Kind(StrEnum):
    """The kinds of shortfall of a record against its vocabulary; one reader each (document)."""

    ITEM_ABOUT_NO_TERM = "item-about-no-term"


@dataclass(frozen=True)
class Finding:
    """One thing a kind found: the id of its subject, its bucket and its title."""

    subject: str
    bucket: str
    title: str
