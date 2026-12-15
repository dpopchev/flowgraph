"""A Risk: an event that may happen, the kind of work item whose ids are written `R-0001`.

Its title names the event and its criterion is a Hazard: the trigger, the impact and the response.
"""

import re

from flowgraph.criterion import Hazard
from flowgraph.work_item import WorkItemId, make_kind, make_work_item_id

# The kind of a Risk.
RISK = make_kind("Risk", "a", "R", Hazard)


def make_risk_id(number: int) -> WorkItemId:
    """The id of the Risk with that number; raises WorkItemIdError when it is below 1."""
    return make_work_item_id(RISK, number)


def is_risk_id(text: str) -> bool:
    """True when the text is written as the id of a Risk: `R-` and a number."""
    return re.fullmatch(r"R-\d+", text) is not None
