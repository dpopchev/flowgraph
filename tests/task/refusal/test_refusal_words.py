"""The words of a refusal: each one is worded by one function, the same everywhere."""

import pytest

from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    NotStartedError,
    completed_already,
    in_backlog,
    unblock_first,
)

pytestmark = pytest.mark.model


def test_completed_already_words_a_bare_item() -> None:
    error = completed_already("T-0001")
    assert (type(error), str(error)) == (CompletedAlreadyError, "T-0001 is completed already")


def test_completed_already_words_a_refused_prefix() -> None:
    error = completed_already("S-0002", "F-0001 cannot be removed: ")
    assert (type(error), str(error)) == (
        CompletedAlreadyError,
        "F-0001 cannot be removed: S-0002 is completed already",
    )


def test_in_backlog_words_the_start() -> None:
    error = in_backlog("F-0001")
    assert (type(error), str(error)) == (NotStartedError, "F-0001 is in Backlog: start it first")


def test_unblock_first_words_the_unblock() -> None:
    error = unblock_first("S-0003")
    assert (type(error), str(error)) == (BlockedError, "S-0003 is blocked: unblock it first")
