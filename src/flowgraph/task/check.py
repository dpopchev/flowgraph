"""The check of a Task: the command that checks it, and what fgraph complete asks of it."""

from dataclasses import dataclass
from typing import assert_never

from flowgraph.criterion import said


@dataclass(frozen=True)
class RedFirst:
    """A check that must fail before the work: fgraph complete asks its red."""

    command: str


@dataclass(frozen=True)
class Guard:
    """A check meant to pass on its first run: fgraph complete asks no red of it."""

    command: str


@dataclass(frozen=True)
class NoCheck:
    """A Task with no check: none is a value of its check, not a missing one."""


# The one value of no check.
NO_CHECK = NoCheck()

# What checks a Task: a command that fails first, a command meant to pass at once, or none.
TaskCheck = RedFirst | Guard | NoCheck


class GuardError(ValueError):
    """A guard given with no check."""


def make_check(command: str | None, guard: bool) -> TaskCheck:
    """The check of a Task: none, a guard or one that fails first.

    Raises EmptyPartError when the command is given and blank and GuardError when a guard is
    given with no command.
    """
    if command is None:
        if guard:
            raise GuardError("a guard needs its check: --guard is given with --check COMMAND")
        return NO_CHECK
    kept = said("check", command)
    return Guard(kept) if guard else RedFirst(kept)


def check_command(check: TaskCheck) -> str | None:
    """The command of the check, None when there is none."""
    match check:
        case RedFirst(command) | Guard(command):
            return command
        case NoCheck():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def is_guard(check: TaskCheck) -> bool:
    """Whether the check is a guard."""
    match check:
        case Guard():
            return True
        case RedFirst() | NoCheck():
            return False
        case _ as unreachable:
            assert_never(unreachable)
