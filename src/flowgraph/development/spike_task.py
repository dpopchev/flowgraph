"""The one Task of a Spike: its check built by fgraph, and the refusal of a second Task (S-0311).

With the development on, a Task added to a Spike with no --check takes the check that reads the
progress entries of that Spike for its proposed answer, and is a guard; a Spike holds one Task,
a removed one not counted and a completed one counted.
"""

from flowgraph.item.id import id_spelled
from flowgraph.spike.model import SPIKE, is_spike_id, parse_spike_id, spike_id_text
from flowgraph.store.store import Store
from flowgraph.task import RemovedTask, TaskIdError, parse_task_id, task_id_text

# The check of the Task of a Spike: a progress entry that opens with its proposed answer.
BUILT = (
    "fgraph show {spike} --format json | jq -e"
    " '.progress[] | select(.text | startswith(\"Proposed answer: \"))'"
)
# The refusal of a second Task on a Spike.
HOLDS = "{spike} holds its one Task, {task}: a Spike holds one Task"
# The refusal of a check given to the Task of a Spike, with the development on or off.
NO_CHECK = (
    "the Task of a Spike takes no --check: fgraph writes its check, which reads its proposed answer"
)


class SpikeTaskError(ValueError):
    """A Task added to a Spike that holds a Task not removed, or given a check."""


def spike_task_check(spike: str) -> str:
    """The check of the one Task of the Spike written as the text, its id written in full."""
    return BUILT.format(spike=spike_id_text(parse_spike_id(id_spelled(spike))))


def spike_task_asked(parent: str, check: str | None, enabled: bool) -> bool:
    """True when the add makes the Task: development on, the parent a Spike, no check given."""
    return enabled and check is None and is_spike_id(parent)


def task_check_given(parent: str, check: str | None, enabled: bool) -> str | None:
    """The check the add of a Task carries: the built one when it is asked for, else the given."""
    return spike_task_check(parent) if spike_task_asked(parent, check, enabled) else check


def check_spike_task_unchecked(parent: str, check: str | None) -> None:
    """Refuse a check given to the Task of a Spike, whatever the development.

    Raises SpikeTaskError saying that the Task of a Spike takes no --check; a Story as parent, or
    no check given, reads nothing.
    """
    if check is not None and is_spike_id(parent):
        raise SpikeTaskError(NO_CHECK)


def check_spike_task_amended(task: str, check: str | None, store: Store) -> None:
    """Refuse a check given to amend a Task that a Spike holds, whatever the development.

    Raises SpikeTaskError as the add of that Task does, so the Task keeps the check it has; no
    check given, an id that is no Task's or a Task no Spike holds reads nothing more.
    """
    if check is None:
        return
    try:
        named = task_id_text(parse_task_id(task))
    except TaskIdError:
        return
    if any(held.id == named for row in store.find_work_item_rows(SPIKE) for held in row.tasks):
        raise SpikeTaskError(NO_CHECK)


def check_one_task(parent: str, enabled: bool, store: Store) -> None:
    """Refuse a Task added to a Spike that holds one not removed, with the development on.

    Raises SpikeTaskError naming the Spike and its Task; a Story as parent, or the development
    off, reads nothing.
    """
    if not enabled or not is_spike_id(parent):
        return
    spike_id = parse_spike_id(id_spelled(parent))
    spike = store.load_work_item(spike_id)
    held = next((task for task in spike.tasks if not isinstance(task, RemovedTask)), None)
    if held is not None:
        raise SpikeTaskError(
            HOLDS.format(spike=spike_id_text(spike_id), task=task_id_text(held.id))
        )
