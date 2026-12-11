"""The parts a Feature holds in every state: parts_of gives them, FeatureParts names them."""

import dataclasses
from datetime import UTC, datetime

import pytest

from flowgraph.feature.moves import blocked_feature, started_feature
from flowgraph.feature.state import (
    BlockedFeature,
    CompletedFeature,
    Feature,
    FeatureParts,
    RemovedFeature,
    StartedFeature,
    make_feature,
    noted_feature,
    parts_of,
)
from flowgraph.knowledge import FINDING, make_knowledge_line
from flowgraph.parent import make_feature_id

pytestmark = pytest.mark.edge

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
LINE = make_knowledge_line(FINDING, "the first", ON)
ID = make_feature_id(1)
FEATURE = noted_feature(
    make_feature(ID, "a title", ["a criterion"], "why", CREATED, about=("a term",)), LINE
)
PARTS = FeatureParts(
    id=ID,
    title="a title",
    description="why",
    criteria=("a criterion",),
    created=CREATED,
    knowledge=(LINE,),
    about=("a term",),
    external_name=None,
)


def test_parts_of_a_started_feature_gives_the_parts_it_holds() -> None:
    assert parts_of(started_feature(FEATURE, ON)) == PARTS


def test_parts_of_a_blocked_feature_gives_the_parts_it_holds() -> None:
    blocked = blocked_feature(started_feature(FEATURE, ON), "a reason", "the sponsor", ON)
    assert parts_of(blocked) == PARTS


def test_feature_parts_names_the_fields_all_five_states_share() -> None:
    states = (Feature, StartedFeature, BlockedFeature, CompletedFeature, RemovedFeature)
    shared = frozenset.intersection(
        *(frozenset(field.name for field in dataclasses.fields(state)) for state in states)
    )
    assert FeatureParts.__required_keys__ == shared
