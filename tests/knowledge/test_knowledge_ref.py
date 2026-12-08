"""The parts of a knowledge list as an answer holds them: each with the ref of its place."""

import pytest

from flowgraph.knowledge import with_refs

pytestmark = pytest.mark.view


def test_each_part_gets_the_ref_of_its_place() -> None:
    parts = with_refs("S-0001", [{"text": "a"}, {"text": "b"}])
    assert [part["ref"] for part in parts] == ["S-0001#1", "S-0001#2"]


def test_a_part_keeps_its_other_keys() -> None:
    assert with_refs("S-0001", [{"text": "a"}]) == [{"text": "a", "ref": "S-0001#1"}]


def test_no_part_gives_no_ref() -> None:
    assert with_refs("S-0001", []) == []
