"""The refusal of a block and of an unblock of a work item, in the words every command prints."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.task import Move, NotBlockedError, NotStartedError
from flowgraph.work_item import (
    RemovedAlreadyError,
    make_kind,
    make_work_item,
    make_work_item_id,
    removed_work_item,
)
from flowgraph.work_item.state import work_item_refusal

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ID = make_work_item_id(make_kind("Story", "a", "S"), 1)
BACKLOG = make_work_item(ID, "a title", make_scenario("a", "b", "c"), "", CREATED)
REMOVED = removed_work_item(BACKLOG, "filed by mistake", CREATED)


def test_a_block_in_backlog_is_refused_as_not_started() -> None:
    error = work_item_refusal(Move.BLOCK, BACKLOG)
    assert (type(error), str(error)) == (NotStartedError, "S-0001 is in Backlog: start it first")


def test_a_block_when_removed_is_refused_as_removed() -> None:
    error = work_item_refusal(Move.BLOCK, REMOVED)
    assert (type(error), str(error)) == (RemovedAlreadyError, "S-0001 is removed already")


def test_an_unblock_when_removed_is_refused_as_not_blocked() -> None:
    error = work_item_refusal(Move.UNBLOCK, REMOVED)
    assert (type(error), str(error)) == (NotBlockedError, "S-0001 is not blocked")
