"""The port of the tracker for the text of a counterpart: what it is put back to, and the
callable that writes it.

Split from `flowgraph.tracker.port`, which gives the write on its Port and names these again; the
refusal of a tracker that writes no text stays there, beside TrackerError, since this module
importing it would be a cycle.
"""

from collections.abc import Callable
from dataclasses import dataclass

from flowgraph.work_item.external_name import ExternalName


@dataclass(frozen=True)
class Text:
    """What the counterpart of the name is put back to: the title and the description of its
    item, the description as plain text, its lines separated by a new line."""

    name: ExternalName
    title: str
    description: str


# Write the title and the description of the counterpart the text names, nothing else of it.
# Raises TokenRefusedError when the tracker refuses the token, TrackerError when it refuses or
# fails otherwise.
WriteText = Callable[[Text], None]
