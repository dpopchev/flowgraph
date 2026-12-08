"""The check of a Task: its command is needed with the development on, refused with it off.

A Task that holds one is completed only while it passes: the complete runs it through a runner
given as a callable, the kind the gate of a landing is run through.
"""

import shlex
from pathlib import Path

from flowgraph.development.gate import RunGate
from flowgraph.record import DEVELOPMENT_ENABLED

# The form of board 1, a command then -> and an expected result, is refused (B-0046): the shell
# reads a bare -> as a redirection into a file, so the command before it alone is judged.
NO_ARROW = (
    "a check takes no -> with an expected result: it is one shell command judged by its exit status"
    " -- the shell reads a bare -> as a redirection into a file"
)


class CheckError(ValueError):
    """A Task added without its check with the development on, or added or amended with one off
    or with a bare -> in its check."""


class TaskCheckError(Exception):
    """A Task completed while its check fails, or whose check held before its work (B-0047).

    Names the Task and the command, and the status it exited with or the first work commit.
    """


def check_task_passes(
    task: str, check: str | None, directory: Path, run_check: RunGate, verb: str = "complete"
) -> None:
    """Run the check of the Task in the directory; a Task that holds none runs nothing.

    Raises TaskCheckError naming the Task, the verb, the command and its status when it exits
    with another status than 0.
    """
    if not check:
        return
    status = run_check(check, directory)
    if status != 0:
        said = f'its check "{check}" exited with status {status}'
        raise TaskCheckError(f"{task} cannot {verb}: {said}")


def _refuse_check_off(check: str | None, development_on: bool, config_file: Path) -> None:
    """Raise CheckError naming the key that turns the development on when a check is given off."""
    if check is not None and not development_on:
        turn_on = f"set {DEVELOPMENT_ENABLED} = true in {config_file}"
        raise CheckError(f"a Task takes no --check: the development is off -- {turn_on}")


def _refuse_bare_arrow(check: str | None) -> None:
    """Raise CheckError when a check given holds a bare -> as one of its shell words.

    A check the shell cannot split, as one whose quote does not close, is taken as it is.
    """
    if check is None:
        return
    try:
        words = shlex.split(check, posix=False)
    except ValueError:
        return
    if "->" in words:
        raise CheckError(NO_ARROW)


def check_task_checked(check: str | None, development_on: bool, config_file: Path) -> None:
    """Refuse a Task added without a check with the development on, or with one with it off.

    Raises CheckError naming --check when it is left out with the development on, and naming the
    key that turns the development on, in that file, when one is given with it off.
    """
    if development_on and check is None:
        raise CheckError("the development is on, so a Task is added with --check COMMAND")
    _refuse_check_off(check, development_on, config_file)
    _refuse_bare_arrow(check)


def check_task_amended(check: str | None, development_on: bool, config_file: Path) -> None:
    """Refuse an amend of a Task that gives a check with the development off.

    An amend keeps the parts not given, so none is asked of one that names none; with the
    development on a check given is kept. Raises CheckError as the add of a Task does, and for a
    check holding a bare -> in its shell words, whatever the development.
    """
    _refuse_check_off(check, development_on, config_file)
    _refuse_bare_arrow(check)
