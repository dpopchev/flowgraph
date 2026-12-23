"""The category of a term of the business: one of four words, kept in its file only when set.

A term with no category is read as it was before: nothing of its file changes. The category says
what sort of thing of the business the term names, so it is held once here, and a term of the
process takes none.
"""

from enum import StrEnum


class Category(StrEnum):
    """The sort of thing a term names, each its word as the record writes it."""

    WORKFLOW = "workflow"
    ACTIVITY = "activity"
    ACTOR = "actor"
    RELATION = "relation"


# The words of the categories, in the order the record lists them.
CATEGORIES = tuple(category.value for category in Category)

# The word of an amend that takes a category back.
TAKEN_BACK = "none"
