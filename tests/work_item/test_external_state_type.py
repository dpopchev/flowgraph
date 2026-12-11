"""Every state of a work item and of a Feature holds the one ExternalName type, or none."""

import typing

import pytest

from flowgraph.feature.state import (
    BlockedFeature,
    CompletedFeature,
    Feature,
    RemovedFeature,
    StartedFeature,
)
from flowgraph.work_item.external_name import (
    ExternalName,
    ExternalNameError,
    held_external_name,
)
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
)

WORK_ITEM_STATES = [WorkItem, StartedWorkItem, BlockedWorkItem, CompletedWorkItem, RemovedWorkItem]
FEATURE_STATES = [Feature, StartedFeature, BlockedFeature, CompletedFeature, RemovedFeature]


@pytest.mark.parametrize("state", WORK_ITEM_STATES, ids=lambda state: state.__name__)
def test_work_item_state_holds_external_name(state: type) -> None:
    """Each state of a work item holds its external name as ExternalName or none."""
    assert typing.get_type_hints(state)["external_name"] == ExternalName | None


@pytest.mark.parametrize("state", FEATURE_STATES, ids=lambda state: state.__name__)
def test_feature_state_holds_external_name(state: type) -> None:
    """Each state of a Feature holds its external name as ExternalName or none."""
    assert typing.get_type_hints(state)["external_name"] == ExternalName | None


def test_held_external_name_wraps_the_text() -> None:
    """A held name that is not blank is made an ExternalName, kept as written."""
    assert held_external_name("AB#123") == "AB#123"


def test_held_external_name_refuses_a_blank_name() -> None:
    """A blank held name raises ExternalNameError."""
    with pytest.raises(ExternalNameError):
        held_external_name("  ")
