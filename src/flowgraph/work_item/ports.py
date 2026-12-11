"""The ports of a work item: the callables that find, load and save it, wired by the store.

Split from `flowgraph.work_item.model`, which holds the states they read and write.
"""

from collections.abc import Callable

from flowgraph.work_item.id import WorkItemId
from flowgraph.work_item.model import WorkItemState
from flowgraph.work_item.views import WorkItemRow

# The rows of the work items in the record; an empty list when it holds none.
FindWorkItemRows = Callable[[], list[WorkItemRow]]

# The ids of every Task in the record, as written; an empty list when it holds none.
FindTaskIds = Callable[[], list[str]]

# The work item of that id, whole; raises WorkItemNotFoundError when the record holds none.
LoadWorkItem = Callable[[WorkItemId], WorkItemState]

# Save the work item whole.
SaveWorkItem = Callable[[WorkItemState], None]
