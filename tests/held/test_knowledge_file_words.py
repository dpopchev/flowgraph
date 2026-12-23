"""The kind and the mark of a held knowledge line are the Enums LineKind and LineMark."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from flowgraph.held.knowledge_file import KnowledgeFile
from flowgraph.knowledge import LineKind, LineMark

pytestmark = pytest.mark.model

NOTED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)


def test_the_kind_of_a_held_knowledge_line_is_line_kind() -> None:
    assert KnowledgeFile.model_fields["kind"].annotation is LineKind


def test_the_mark_of_a_held_knowledge_line_is_line_mark_or_none() -> None:
    assert KnowledgeFile.model_fields["mark"].annotation == LineMark | None


def test_a_held_kind_that_is_no_line_kind_is_refused_as_before() -> None:
    with pytest.raises(
        ValidationError, match="Input should be 'finding', 'decision' or 'deviation'"
    ):
        KnowledgeFile.model_validate({"kind": "bogus", "text": "a text", "noted": NOTED})


def test_a_held_mark_that_is_no_line_mark_is_refused_as_before() -> None:
    table = {"kind": "finding", "text": "a text", "noted": NOTED, "mark": "bogus"}
    with pytest.raises(ValidationError, match="Input should be 'standing' or 'open'"):
        KnowledgeFile.model_validate(table)
