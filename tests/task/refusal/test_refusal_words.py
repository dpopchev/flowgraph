"""The words of a refusal: each one is worded by one function, the same everywhere."""

import pytest

from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    NotBlockedError,
    NotStartedError,
    StartedAlreadyError,
    TaskRemovedError,
    completed_already,
    in_backlog,
    is_blocked,
    not_blocked,
    started_already,
    task_removed,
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


def test_not_blocked_words_the_bare_item() -> None:
    error = not_blocked("T-0001")
    assert (type(error), str(error)) == (NotBlockedError, "T-0001 is not blocked")


def test_started_already_words_the_bare_item() -> None:
    error = started_already("F-0001")
    assert (type(error), str(error)) == (StartedAlreadyError, "F-0001 is started already")


def test_started_already_words_a_refused_prefix() -> None:
    error = started_already("S-0002", "F-0001 cannot be removed: ")
    assert (type(error), str(error)) == (
        StartedAlreadyError,
        "F-0001 cannot be removed: S-0002 is started already",
    )


def test_is_blocked_words_the_bare_item() -> None:
    error = is_blocked("S-0003")
    assert (type(error), str(error)) == (BlockedError, "S-0003 is blocked")


def test_is_blocked_words_a_refused_prefix() -> None:
    error = is_blocked("S-0003", "F-0001 cannot be removed: ")
    assert (type(error), str(error)) == (
        BlockedError,
        "F-0001 cannot be removed: S-0003 is blocked",
    )


def test_is_blocked_appends_the_rest() -> None:
    error = is_blocked("T-0001", rest=": its title is amended in Backlog alone")
    assert (type(error), str(error)) == (
        BlockedError,
        "T-0001 is blocked: its title is amended in Backlog alone",
    )


def test_task_removed_words_the_bare_item() -> None:
    error = task_removed("T-0001")
    assert (type(error), str(error)) == (TaskRemovedError, "T-0001 is removed already")
