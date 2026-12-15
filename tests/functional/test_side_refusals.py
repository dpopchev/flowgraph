"""The refusals of a word that is no side, and the runs that take one, as fgraph prints them today.

Run in process through tests/functional/command.py on the files of a record in a temporary
directory; argparse writes its refusal to the standard error of the process, read by capfd.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TERM = ["add", "term", "priority", "--means", "a rank of a ticket"]
NOTE_PROJECT = ["note", "S-0001", "--finding", "the queue is one file", "--side", "project"]
NOTE_PROCESS = ["note", "S-0001", "--finding", "the lane lists its tasks", "--side", "process"]
NOTE_NONE = ["note", "S-0001", "--finding", "the line has no side"]
REFUSED = "error: argument --side: invalid choice: 'nothing' (choose from 'project', 'process')"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of a story, a term and three lines: of the project, of the process, of none."""
    for argv in (ADD_STORY, ADD_TERM, NOTE_PROJECT, NOTE_PROCESS, NOTE_NONE):
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


def refusal(argv: list[str], record: Path, capfd: pytest.CaptureFixture[str]) -> tuple[int, str]:
    """The exit status of the run and the last line argparse wrote to the standard error."""
    capfd.readouterr()
    status = fgraph(argv, record).status
    return status, capfd.readouterr().err.splitlines()[-1]


def test_note_refuses_nothing_as_a_side_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    argv = ["note", "S-0001", "--finding", "a text", "--side", "nothing"]
    assert refusal(argv, record, capfd) == (2, f"fgraph note: {REFUSED}")


def test_knowledge_refuses_nothing_as_a_side_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    argv = ["knowledge", "--side", "nothing"]
    assert refusal(argv, record, capfd) == (2, f"fgraph knowledge: {REFUSED}")


def test_place_refuses_nothing_as_a_side_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    argv = ["place", "S-0001#3", "--side", "nothing"]
    assert refusal(argv, record, capfd) == (2, f"fgraph place: {REFUSED}")


def test_amend_refuses_nothing_as_a_side_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    argv = ["amend", "priority", "--side", "nothing"]
    assert refusal(argv, record, capfd) == (2, f"fgraph amend: {REFUSED}")


def test_note_on_the_side_of_the_project_prints_noted(record: Path) -> None:
    outcome = fgraph(["note", "S-0001", "--finding", "a new line", "--side", "project"], record)
    assert (outcome.status, outcome.out) == (0, "noted S-0001\n")


def test_place_on_the_side_of_the_project_prints_placed(record: Path) -> None:
    outcome = fgraph(["place", "S-0001#3", "--side", "project"], record)
    assert (outcome.status, outcome.out) == (0, "placed S-0001#3 on project\n")


def test_place_on_a_line_that_holds_a_side_is_refused_as_it_is_today(record: Path) -> None:
    outcome = fgraph(["place", "S-0001#1", "--side", "process"], record)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: S-0001#1 holds the side project already: a side is set once",
    )


def test_amend_on_the_side_of_the_process_prints_put(record: Path) -> None:
    outcome = fgraph(["amend", "priority", "--side", "process"], record)
    assert (outcome.status, outcome.out) == (0, "put priority on the side of the process\n")
