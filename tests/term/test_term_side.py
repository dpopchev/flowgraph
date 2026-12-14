"""The side of a term: kept in its file for the process alone, read back whole."""

import tomllib
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.term import TermFileError, make_term, read_term, write_term
from flowgraph.term.process import TermOf, term_of

pytestmark = pytest.mark.edge

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
SPRINT = make_term("sprint", "a stretch of work", ADDED)
FILE = Path("terms") / "sprint.toml"
HEAD = 'name = "sprint"\nmeaning = "a stretch of work"\nadded = 2026-01-01T00:00:00Z\n'


def test_a_term_is_of_the_project_by_default() -> None:
    assert SPRINT.side is TermOf.PROJECT


def test_a_term_of_the_process_is_written_with_its_side(tmp_path: Path) -> None:
    write_term(tmp_path, replace(SPRINT, side=TermOf.PROCESS))
    written = tomllib.loads((tmp_path / FILE).read_text("utf-8"))
    assert written["side"] == "process"


def test_a_term_of_the_process_reads_back_whole(tmp_path: Path) -> None:
    held = replace(SPRINT, side=TermOf.PROCESS)
    write_term(tmp_path, held)
    assert read_term(tmp_path, "sprint") == held


def test_a_term_of_the_project_is_written_with_no_side_key(tmp_path: Path) -> None:
    write_term(tmp_path, SPRINT)
    assert "side" not in tomllib.loads((tmp_path / FILE).read_text("utf-8"))


def test_a_file_with_no_side_reads_as_of_the_project(tmp_path: Path) -> None:
    (tmp_path / "terms").mkdir()
    (tmp_path / FILE).write_text(HEAD, encoding="utf-8")
    assert read_term(tmp_path, "sprint").side is TermOf.PROJECT


def test_a_file_with_side_project_reads_as_of_the_project(tmp_path: Path) -> None:
    (tmp_path / "terms").mkdir()
    (tmp_path / FILE).write_text(HEAD + 'side = "project"\n', encoding="utf-8")
    assert read_term(tmp_path, "sprint").side is TermOf.PROJECT


def test_a_file_with_another_side_is_refused_naming_the_file(tmp_path: Path) -> None:
    (tmp_path / "terms").mkdir()
    (tmp_path / FILE).write_text(HEAD + 'side = "x"\n', encoding="utf-8")
    with pytest.raises(TermFileError, match=r"sprint\.toml holds no term"):
        read_term(tmp_path, "sprint")


@pytest.mark.parametrize("held", [TermOf.PROJECT, TermOf.PROCESS])
def test_one_of_the_22_names_is_of_the_process_whatever_is_held(held: TermOf) -> None:
    assert term_of("gate", held) is TermOf.PROCESS


def test_a_name_of_none_of_the_22_takes_the_side_held() -> None:
    assert term_of("sprint", TermOf.PROCESS) is TermOf.PROCESS


def test_a_name_of_none_of_the_22_is_of_the_project_with_no_side_held() -> None:
    assert term_of("sprint") is TermOf.PROJECT
