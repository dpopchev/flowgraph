"""The callable run() of src/flowgraph/cli.py takes for an effect when it is given none.

A wait that does not wait, the configuration at its defaults, a lock that locks nothing, a
tracker that refuses the push, and for the rest a contract that raises, since such a run must
not make that effect.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Never

from flowgraph.command.seed import Seeding
from flowgraph.record import Config, make_config
from flowgraph.tracker.port import TrackerAccess, TrackerError


def no_wait(seconds: float) -> None:
    """The wait of a run given none: the next frame of watch follows at once."""


def no_config(record: Path) -> Config:
    """The configuration of a run given none to read: the defaults, whatever the record holds."""
    return make_config("")


@contextmanager
def no_lock(record: Path) -> Iterator[None]:
    """The lock of a run given none: its block runs and nothing is locked."""
    yield


def no_gate(command: str, directory: Path) -> Never:
    """The gate of a run given none to run it: a contract, such a run lands under no gate."""
    raise AssertionError(f"run() was given no run_gate to run {command!r} in {directory}")


def no_check(command: str, directory: Path) -> Never:
    """The check runner of a run given none: a contract, such a run completes no checked Task."""
    raise AssertionError(f"run() was given no run_check to run {command!r} in {directory}")


def no_red(command: str, directory: Path) -> Never:
    """The red runner of a run given none: a contract, such a run completes no red-first Task."""
    raise AssertionError(f"run() was given no run_red to run {command!r} in {directory}")


def no_dir(path: Path) -> Never:
    """The make_dir of a run given none: a contract, such a run makes no record."""
    raise AssertionError(f"run() was given no make_dir to make {path}")


def no_removal(path: Path) -> Never:
    """The remove_dir of a run given none: a contract, such a run removes no record."""
    raise AssertionError(f"run() was given no remove_dir to remove {path}")


def no_seed(seeding: Seeding) -> Never:
    """The seed of a run given none: a contract, such a run builds no record."""
    raise AssertionError(f"run() was given no seed to build {seeding.directory}")


def no_serve() -> Never:
    """The serve of a run given none: a contract, such a run serves no tools."""
    raise AssertionError("run() was given no serve to serve the tools of fgraph")


def no_tracker(access: TrackerAccess) -> Never:
    """The tracker of a run given none: a refusal (exit 2), such a run pushes to no tracker."""
    raise TrackerError(f"this run of fgraph is given no tracker to push to: {access.name}")


def no_version() -> Never:
    """The version of a run given none to read: a contract, such a run names no version."""
    raise AssertionError("run() was given no version to read")
