"""The slug of a work item: the words of its branch name after the id."""

import re
from dataclasses import dataclass

# The words of a title its slug is made of, when no slug is given.
SLUG_WORDS = 4

# Lower-case letters and digits, in words joined by one hyphen.
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Slug:
    """The words of a branch name after the id: lower-case letters and digits joined by hyphens."""

    text: str


class SlugError(ValueError):
    """A text that is no slug."""


def make_slug(text: str) -> Slug:
    """The slug written as the text.

    Raises SlugError when it is empty or holds anything but lower-case ASCII letters and digits
    in words joined by one hyphen.
    """
    if SLUG.fullmatch(text) is None:
        raise SlugError(
            f"{text!r} is no slug: it is lower-case letters and digits joined by hyphens"
        )
    return Slug(text)


def slug_of_title(title: str) -> Slug:
    """The slug of a title: its first four words, lower-cased, each kept to its letters and digits.

    A word left with no letter or digit is skipped. Raises SlugError when no word is left.
    """
    words = [re.sub(r"[^a-z0-9]", "", word) for word in title.lower().split()]
    return make_slug("-".join([word for word in words if word][:SLUG_WORDS]))
