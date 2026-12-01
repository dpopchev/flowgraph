"""The synthetic record of make bench, written on 100 files and read back through the store."""

from pathlib import Path

import pytest

from flowgraph.record.store import open_files
from flowgraph.story import STORY
from flowgraph.work_item import WorkItemRow
from tests.bench.synthetic import Questions, synthetic_record

pytestmark = pytest.mark.edge


@pytest.fixture(name="written", scope="module")
def fixture_written(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Questions]:
    directory = tmp_path_factory.mktemp("synthetic")
    return directory, synthetic_record(directory, files=100)


def test_the_store_holds_one_story_per_file(written: tuple[Path, Questions]) -> None:
    directory, _ = written
    assert len(open_files(directory / ".fgraph").find_work_item_rows(STORY)) == 100


def test_the_record_holds_twenty_terms(written: tuple[Path, Questions]) -> None:
    directory, _ = written
    assert len(open_files(directory / ".fgraph").terms.find_term_names()) == 20


def test_two_stories_are_started(written: tuple[Path, Questions]) -> None:
    directory, _ = written
    rows = open_files(directory / ".fgraph").find_work_item_rows(STORY)
    assert sum(row.state == "started" for row in rows) == 2


def row_of(directory: Path, story_id: str) -> WorkItemRow:
    rows = open_files(directory / ".fgraph").find_work_item_rows(STORY)
    return next(row for row in rows if row.id == story_id)


def test_the_fiftieth_story_depends_on_the_forty_ninth(written: tuple[Path, Questions]) -> None:
    directory, _ = written
    assert row_of(directory, "S-0050").depends_on == ["S-0049"]


def test_the_fifty_first_story_depends_on_none(written: tuple[Path, Questions]) -> None:
    directory, _ = written
    assert row_of(directory, "S-0051").depends_on == []


def test_the_questions_ask_the_three_edges(written: tuple[Path, Questions]) -> None:
    _, questions = written
    assert questions.waits == ("about", "S-0050", "--through")


def test_a_record_of_a_count_below_fifty_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        synthetic_record(tmp_path, files=60)
