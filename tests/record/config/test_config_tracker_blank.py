"""A blank tracker key is refused naming what it takes: a type, a state, a tag, a path or a name."""

import pytest

from flowgraph.record.config import ConfigError, make_config

pytestmark = pytest.mark.edge


@pytest.mark.parametrize(
    ("key", "takes"),
    [
        ("type-feature", "a type name"),
        ("type-story", "a type name"),
        ("type-bug", "a type name"),
        ("type-spike", "a type name"),
        ("type-upkeep", "a type name"),
        ("type-risk", "a type name"),
        ("state-backlog", "a state name"),
        ("state-in-progress", "a state name"),
        ("state-completed", "a state name"),
        ("state-removed", "a state name"),
        ("tag-feature", "a tag"),
        ("tag-story", "a tag"),
        ("tag-bug", "a tag"),
        ("tag-spike", "a tag"),
        ("tag-upkeep", "a tag"),
        ("tag-risk", "a tag"),
        ("tag-blocked", "a tag"),
        ("tag-new", "a tag"),
        ("area", "an area path"),
        ("iteration", "an iteration path"),
        ("organization", "an organization name"),
        ("project", "a project name"),
        ("team", "a team name"),
        ("token-file", "a path"),
    ],
)
def test_a_blank_tracker_key_is_refused_saying_what_it_takes(key: str, takes: str) -> None:
    with pytest.raises(ConfigError) as refused:
        make_config(f'[tracker]\n{key} = ""\n')
    assert str(refused.value) == f'tracker.{key} is "": it takes {takes}'
