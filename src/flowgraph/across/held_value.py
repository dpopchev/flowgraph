"""The value a key lists: a variant of the configuration read to its text or count.

Each reader answers None for the variant that holds no value -- no limit, no gate, no bump, no
install, no archive -- which the listing shows as `none`.
"""

from typing import assert_never

from flowgraph.record.archive import Archive, Archived, Unarchived
from flowgraph.record.layers import (
    BumpedBy,
    Bumping,
    Gate,
    Gated,
    InstalledBy,
    Installing,
    Limit,
    NotBumped,
    NotInstalled,
    Parallel,
    Ungated,
    Unlimited,
)


def most(limit: Limit) -> int | None:
    """The count the limit holds; None for no limit."""
    match limit:
        case Parallel(most):
            return most
        case Unlimited():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def command(gate: Gate) -> str | None:
    """The command line the gate holds; None for no gate."""
    match gate:
        case Gated(command):
            return command
        case Ungated():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def bump(bump: Bumping) -> str | None:
    """The command line the bump holds; None for no bump."""
    match bump:
        case BumpedBy(command):
            return command
        case NotBumped():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def install(install: Installing) -> str | None:
    """The command line the install holds; None for no install."""
    match install:
        case InstalledBy(command):
            return command
        case NotInstalled():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def board(archive: Archive) -> str | None:
    """The path the archive holds; None for no archive."""
    match archive:
        case Archived(board):
            return board
        case Unarchived():
            return None
        case _ as unreachable:
            assert_never(unreachable)
