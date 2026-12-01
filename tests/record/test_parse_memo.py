"""The parse memo of U-0047: a text is parsed once in a run, and again in the next."""

import tomllib
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.record.parse_memo import parse_toml, per_run
from flowgraph.term import make_term, read_term, write_term

TEXT = 'name = "gate"\n'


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


def test_a_text_is_parsed_once_in_a_run(calls: list[str]) -> None:
    @per_run
    def run() -> None:
        parse_toml(TEXT)
        parse_toml(TEXT)

    run()
    assert calls == [TEXT]


def test_a_changed_text_is_parsed_anew_in_a_run(calls: list[str]) -> None:
    @per_run
    def run() -> None:
        parse_toml(TEXT)
        parse_toml(TEXT + 'other = "x"\n')

    run()
    assert len(calls) == 2


def test_the_parse_is_what_tomllib_gives(calls: list[str]) -> None:
    assert per_run(parse_toml)(TEXT) == {"name": "gate"}


def test_the_next_run_parses_again(calls: list[str]) -> None:
    run = per_run(parse_toml)
    run(TEXT)
    run(TEXT)
    assert len(calls) == 2


def test_a_run_inside_a_run_has_a_memo_of_its_own(calls: list[str]) -> None:
    inner = per_run(parse_toml)

    @per_run
    def outer() -> None:
        parse_toml(TEXT)
        inner(TEXT)

    outer()
    assert len(calls) == 2


def test_outside_a_run_every_call_parses(calls: list[str]) -> None:
    parse_toml(TEXT)
    parse_toml(TEXT)
    assert len(calls) == 2


def test_a_reader_leaves_the_parse_it_was_given_as_it_was(tmp_path: Path) -> None:
    term = make_term("gate", "a check", datetime(2026, 1, 1, tzinfo=UTC))
    (tmp_path / "terms").mkdir()
    write_term(tmp_path, term)
    text = (tmp_path / "terms" / "gate.toml").read_text(encoding="utf-8")

    @per_run
    def run() -> bool:
        before = deepcopy(parse_toml(text))
        read_term(tmp_path, "gate")
        return parse_toml(text) == before

    assert run()
