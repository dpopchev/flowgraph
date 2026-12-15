"""The side of a knowledge line: project, process or none, kept in its table and printed."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from flowgraph.criterion import make_scenario
from flowgraph.feature import make_feature, noted_feature, read_feature, write_feature
from flowgraph.held.knowledge_file import KnowledgeFile, knowledge_held, knowledge_primitives
from flowgraph.knowledge import (
    FINDING,
    SIDES,
    SideError,
    knowledge_fields,
    knowledge_row,
    make_knowledge_line,
    side_text,
)
from flowgraph.parent import make_feature_id
from flowgraph.work_item import (
    make_kind,
    make_work_item,
    make_work_item_id,
    noted_work_item,
    read_work_item,
    write_work_item,
)

pytestmark = pytest.mark.edge

NOTED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
TABLE = {"kind": "finding", "text": "a text", "noted": NOTED}
CHORE = make_kind("Chore", "a", "CH")
ITEM_ID = make_work_item_id(CHORE, 1)
ITEM = make_work_item(ITEM_ID, "a title", make_scenario("a", "b", "c"), "", NOTED)
FEATURE_ID = make_feature_id(1)
FEATURE = make_feature(FEATURE_ID, "a title", ["a criterion"], "", NOTED)


def test_a_work_item_keeps_the_side_of_its_line_and_reads_it_back(tmp_path: Path) -> None:
    line = make_knowledge_line(FINDING, "a text", NOTED, side="process")
    write_work_item(tmp_path, noted_work_item(ITEM, line))
    assert read_work_item(tmp_path, ITEM_ID).knowledge == (line,)


def test_a_feature_keeps_the_side_of_its_line_and_reads_it_back(tmp_path: Path) -> None:
    (tmp_path / "items").mkdir()
    line = make_knowledge_line(FINDING, "a text", NOTED, side="project")
    write_feature(tmp_path, noted_feature(FEATURE, line))
    assert read_feature(tmp_path, FEATURE_ID).knowledge == (line,)


def test_the_sides_there_are_project_and_process() -> None:
    assert SIDES == ("project", "process")


def test_a_line_made_with_no_side_holds_none() -> None:
    assert make_knowledge_line(FINDING, "a text", NOTED).side == ""


@pytest.mark.parametrize("side", SIDES)
def test_a_line_made_with_a_side_holds_it(side: str) -> None:
    assert make_knowledge_line(FINDING, "a text", NOTED, side=side).side == side


def test_a_line_made_with_another_word_is_refused_by_name() -> None:
    with pytest.raises(SideError, match=r"^'nothing' is no side: project or process$"):
        make_knowledge_line(FINDING, "a text", NOTED, side="nothing")


def test_the_table_of_a_line_with_a_side_holds_the_key_side() -> None:
    line = make_knowledge_line(FINDING, "a text", NOTED, side="process")
    assert knowledge_primitives(line)["side"] == "process"


def test_the_table_of_a_line_with_no_side_holds_no_key_side() -> None:
    assert "side" not in knowledge_primitives(make_knowledge_line(FINDING, "a text", NOTED))


def test_a_table_with_the_key_side_is_read_back_with_its_side() -> None:
    held = KnowledgeFile.model_validate({**TABLE, "side": "project"})
    assert knowledge_held(held).side == "project"


def test_a_table_with_no_key_side_is_read_as_no_side() -> None:
    assert knowledge_held(KnowledgeFile.model_validate(TABLE)).side == ""


def test_a_table_with_another_word_as_its_side_is_refused_naming_the_key() -> None:
    with pytest.raises(ValidationError, match=r"side"):
        KnowledgeFile.model_validate({**TABLE, "side": "x"})


@pytest.mark.parametrize(("side", "words"), [("project", "  (side project)"), ("", "")])
def test_a_side_ends_a_line_with_its_words_and_none_with_nothing(side: str, words: str) -> None:
    assert side_text(side) == words


def test_the_row_of_a_line_holds_its_side() -> None:
    line = make_knowledge_line(FINDING, "a text", NOTED, side="project")
    assert knowledge_row(line).side == "project"


def test_the_json_fields_of_a_line_hold_the_side() -> None:
    line = make_knowledge_line(FINDING, "a text", NOTED, side="project")
    assert knowledge_fields(knowledge_row(line))["side"] == "project"


def test_the_json_fields_of_a_line_with_no_side_hold_null() -> None:
    line = make_knowledge_line(FINDING, "a text", NOTED)
    assert knowledge_fields(knowledge_row(line))["side"] is None
