"""What proves a completed item: the commit that holds its work, or none."""

import re
from dataclasses import dataclass
from typing import assert_never


@dataclass(frozen=True)
class Commit:
    """The commit that holds the work of an item: its sha, 7 to 40 hex digits."""

    sha: str


@dataclass(frozen=True)
class NoCommit:
    """An item completed without a commit: none is a value of its evidence, not a missing one."""


# The one value of no commit.
NO_COMMIT = NoCommit()

# What proves an item completed: the commit that holds its work, or none.
Evidence = Commit | NoCommit


class CommitError(ValueError):
    """A text that is no commit sha."""


class CommitNeededError(ValueError):
    """An item completed without a commit while the development, whose evidence it is, is on."""


def make_commit(text: str) -> Commit:
    """The commit of that sha.

    Raises CommitError when the text is not 7 to 40 lowercase hex digits.
    """
    if re.fullmatch(r"[0-9a-f]{7,40}", text) is None:
        raise CommitError(f"{text!r} is no commit: it is 7 to 40 hex digits")
    return Commit(text)


def evidence_text(evidence: Evidence) -> str:
    """The evidence as it is written: the sha of its commit, or nothing for none."""
    match evidence:
        case Commit():
            return evidence.sha
        case NoCommit():
            return ""
        case _ as unreachable:
            assert_never(unreachable)


def evidence_written(text: str) -> Evidence:
    """The evidence written as the text: none for nothing, else the commit of that sha.

    Raises CommitError when the text is neither.
    """
    return make_commit(text) if text else NO_COMMIT
