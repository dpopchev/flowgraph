"""The parse memo of U-0047: one memo parses a text once; a store reads through the parse given."""

import tomllib
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import run
from flowgraph.parent import parse_feature_id
from flowgraph.record.parse_memo import Parse, make_memo
from flowgraph.record.store import open_files
from flowgraph.story import STORY
from flowgraph.term import read_term
from flowgraph.work_item import parse_work_item_id

pytestmark = pytest.mark.edge

TEXT = 'name = "gate"\n'
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STEPS = [
    ["add", "feature", "a feature title", "--criterion", "a developer sees it"],
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "story", "a story", *CRITERION, "--parent", "F-0001"],
    ["add", "task", "a task", "--parent", "S-0001", "--output", "an output"],
    ["add", "story", "another story", *CRITERION, "--parent", "F-0001"],
    ["reorder", "S-0002", "--before", "S-0001"],
]
ERRORS = "the setup of the record must succeed"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record in tmp_path: a Feature, a term, two Stories, one with a Task, and the queue."""
    (tmp_path / ".fgraph").mkdir()
    for step in STEPS:
        status = run(
            step,
            tmp_path,
            Path.is_dir,
            lambda _: None,
            lambda _: None,
            open_store=open_files,
            open_git=lambda _: None,
            now=lambda: NOW,
        )
        assert status == 0, ERRORS
    return tmp_path / ".fgraph"


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The texts tomllib.loads was asked to parse, in order."""
    seen: list[str] = []
    real = tomllib.loads

    def loads(text: str) -> dict[str, object]:
        seen.append(text)
        return real(text)

    monkeypatch.setattr(tomllib, "loads", loads)
    return seen


def recording(seen: list[str]) -> Parse:
    """A parse that notes each text it is given, then parses it."""

    def parse(text: str) -> dict[str, Any]:
        seen.append(text)
        return tomllib.loads(text)

    return parse


def text_of(record: Path, name: str) -> str:
    """The text of the file of that name in the record."""
    return (record / name).read_text(encoding="utf-8")


def test_a_text_is_parsed_once_by_one_memo(calls: list[str]) -> None:
    parse = make_memo()
    parse(TEXT)
    parse(TEXT)
    assert calls == [TEXT]


def test_a_changed_text_is_parsed_anew_by_one_memo(calls: list[str]) -> None:
    parse = make_memo()
    parse(TEXT)
    parse(TEXT + 'other = "x"\n')
    assert len(calls) == 2


def test_the_parse_is_what_tomllib_gives(calls: list[str]) -> None:
    assert make_memo()(TEXT) == {"name": "gate"}


def test_a_new_memo_parses_again(calls: list[str]) -> None:
    make_memo()(TEXT)
    make_memo()(TEXT)
    assert len(calls) == 2


def test_two_stores_opened_with_one_memo_parse_a_file_once(record: Path, calls: list[str]) -> None:
    parse = make_memo()
    open_files(record, parse=parse).terms.load_term("gate")
    open_files(record, parse=parse).terms.load_term("gate")
    assert len(calls) == 1


def test_a_reader_leaves_the_parse_it_was_given_as_it_was(record: Path) -> None:
    parse = make_memo()
    before = deepcopy(parse(text_of(record, "terms/gate.toml")))
    read_term(record, "gate", parse=parse)
    assert parse(text_of(record, "terms/gate.toml")) == before


class TestOpenFilesReadsThroughTheParseGiven:
    """Each read of a store of open_files parses the file it reads through the parse given."""

    def test_load_work_item(self, record: Path) -> None:
        seen: list[str] = []
        store = open_files(record, parse=recording(seen))
        store.load_work_item(parse_work_item_id(STORY, "S-0001"))
        assert text_of(record, "items/S-0001.toml") in seen

    def test_find_work_item_detail(self, record: Path) -> None:
        seen: list[str] = []
        store = open_files(record, parse=recording(seen))
        store.find_work_item_detail(parse_work_item_id(STORY, "S-0001"))
        assert text_of(record, "items/S-0001.toml") in seen

    def test_find_work_item_rows(self, record: Path) -> None:
        seen: list[str] = []
        open_files(record, parse=recording(seen)).find_work_item_rows(STORY)
        assert text_of(record, "items/S-0001.toml") in seen

    def test_find_task_ids(self, record: Path) -> None:
        seen: list[str] = []
        open_files(record, parse=recording(seen)).find_task_ids()
        assert text_of(record, "items/S-0001.toml") in seen

    def test_load_feature(self, record: Path) -> None:
        seen: list[str] = []
        open_files(record, parse=recording(seen)).features.load_feature(parse_feature_id("F-0001"))
        assert text_of(record, "items/F-0001.toml") in seen

    def test_load_term(self, record: Path) -> None:
        seen: list[str] = []
        open_files(record, parse=recording(seen)).terms.load_term("gate")
        assert text_of(record, "terms/gate.toml") in seen

    def test_load_queue(self, record: Path) -> None:
        seen: list[str] = []
        open_files(record, parse=recording(seen)).load_queue()
        assert text_of(record, "queue.toml") in seen
