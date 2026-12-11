"""The choice of the steps of a move from the rows of the push before and after it."""

import pytest

from flowgraph.record.config import ConfigError
from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.port import ExternalName, Step
from flowgraph.tracker.push import PushRow
from flowgraph.tracker.step import steps_of

TRACKER = Tracker(
    TrackerName.AZURE_DEVOPS,
    {"feature": "Epic", "story": "Issue"},
    {"backlog": "To Do", "in-progress": "Doing", "completed": "Done"},
    {"story": "story"},
    "blocked",
    "Proj",
    "Sprint",
)


def row(id_: str, kind: str, bucket: str, name: str | None, blocked: bool = False) -> PushRow:
    """A row of the push."""
    return PushRow(id_, kind, bucket, "A title", None, name, blocked)


def test_an_item_whose_bucket_changed_is_stepped_to_the_state_of_its_bucket() -> None:
    before = [row("S-0001", "story", "backlog", "AB#2")]
    after = [row("S-0001", "story", "in-progress", "AB#2")]
    assert steps_of(before, after, TRACKER) == [
        Step(ExternalName("AB#2"), "Doing", "story", "blocked", False)
    ]


def test_an_item_that_became_blocked_is_stepped_blocked() -> None:
    before = [row("S-0001", "story", "in-progress", "AB#2")]
    after = [row("S-0001", "story", "in-progress", "AB#2", True)]
    assert [step.blocked for step in steps_of(before, after, TRACKER)] == [True]


def test_an_item_that_did_not_change_is_not_stepped() -> None:
    same = [row("S-0001", "story", "in-progress", "AB#2")]
    assert steps_of(same, same, TRACKER) == []


def test_an_item_with_no_external_name_is_not_stepped() -> None:
    after = [row("S-0001", "story", "in-progress", None)]
    assert steps_of([row("S-0001", "story", "backlog", None)], after, TRACKER) == []


def test_with_no_rows_before_every_named_item_is_stepped_the_feature_first() -> None:
    after = [row("S-0001", "story", "backlog", "AB#2"), row("F-0001", "feature", "backlog", "AB#1")]
    assert [step.name for step in steps_of(None, after, TRACKER)] == ["AB#1", "AB#2"]


def test_a_changed_item_of_a_kind_with_no_type_raises_the_plan_refusal() -> None:
    after = [row("B-0001", "bug", "in-progress", "AB#3")]
    with pytest.raises(ConfigError, match=r"tracker\.type-bug"):
        steps_of(None, after, TRACKER)


def test_a_changed_item_in_a_bucket_with_no_state_raises_the_plan_refusal() -> None:
    after = [row("S-0001", "story", "removed", "AB#2")]
    with pytest.raises(ConfigError, match=r"tracker\.state-removed"):
        steps_of(None, after, TRACKER)
