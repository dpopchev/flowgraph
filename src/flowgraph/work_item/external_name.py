"""The external name of an item: the name its tracker gives its counterpart, as AB#123.

The one ExternalName type, held by the states of a work item and of a Feature and by the tracker
port. Kept on a work item and a Feature beside its id, as the text their files hold.
"""

from typing import NewType

# The name the tracker gives the counterpart of an item, never blank.
ExternalName = NewType("ExternalName", str)


class ExternalNameError(ValueError):
    """An external name that holds no character other than a blank."""


def make_external_name(text: str) -> ExternalName:
    """The external name the text writes.

    Raises ExternalNameError when the text is blank.
    """
    if not text.strip():
        raise ExternalNameError(f"an external name is never blank: {text!r}")
    return ExternalName(text)


def held_external_name(text: str) -> ExternalName:
    """The external name a held file writes, made once it is read; blank is refused."""
    return make_external_name(text)


def held_external_name_or_none(text: str | None) -> ExternalName | None:
    """The external name a held file writes, or none where it writes none."""
    return None if text is None else held_external_name(text)
