"""The refusal of a start with the development on when git config fgraph.record is absolute.

With an absolute value the worktree of a started work item and the checkout of main read one
record folder, so the Tasks of the work item are written on main, never on its branch (B-0266).
"""

from argparse import Namespace
from collections.abc import Callable
from pathlib import Path

from flowgraph.item.id import is_task_id
from flowgraph.record import Config
from flowgraph.record.config import ConfigError
from flowgraph.record.location import KEY

# The value of the key of the git configuration of the clone the directory is inside, as it was
# typed; None outside a git work tree, with no key and for an empty value; raises nothing.
FindValue = Callable[[Path], str | None]

# The refusal of a start: the id, the key, its value, then the one way out.
ABSOLUTE = (
    "{} cannot start: git config {} names {}, an absolute path, and its worktree would read the "
    "record of main -- name a path relative to the root of the repository with git config {} PATH"
)


# What the refusal names for a start given no id, which takes the first line of the Backlog.
NO_ID = "the first line of the Backlog"


class RecordAbsoluteError(ConfigError):
    """A work item started with the development on while the key of the record is absolute."""


def no_value(directory: Path) -> None:
    """Name no value: the find_value of a run given none."""
    return None


def check_record_relative(
    args: Namespace, config: Config, directory: Path, find_value: FindValue
) -> None:
    """Raise RecordAbsoluteError when the start of a work item or a Feature, with the development
    on, runs under a key fgraph.record whose value is an absolute path; nothing is written.

    A start of a Task, a start with the development off and every other command pass, and so
    does a key that is relative, unset or empty.
    """
    if args.command != "start" or not config.development.enabled:
        return
    if args.id is not None and is_task_id(args.id):
        return
    value = find_value(directory)
    if value is not None and Path(value).is_absolute():
        raise RecordAbsoluteError(ABSOLUTE.format(args.id or NO_ID, KEY, value, KEY))
