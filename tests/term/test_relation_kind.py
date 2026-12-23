"""The two relation words of a term are the members of one StrEnum, in term/relation.py."""

from enum import StrEnum

import pytest

from flowgraph.term.relation import KINDS, RelationKind

pytestmark = pytest.mark.model


def test_relation_kind_is_a_str_enum() -> None:
    assert issubclass(RelationKind, StrEnum)


def test_relation_kind_holds_is_a_then_part_of() -> None:
    assert list(RelationKind) == ["is-a", "part-of"]


def test_the_kinds_of_a_relation_are_the_members_of_relation_kind() -> None:
    assert tuple(RelationKind) == KINDS
