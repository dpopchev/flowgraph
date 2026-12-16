"""A term read from the text of its file, as it is read from the file itself (S-0331)."""

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.term import TermFileError, make_term, read_term, relate, write_term
from flowgraph.term.model import parse_term

pytestmark = pytest.mark.edge

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
TERM = relate(make_term("gate", "a check every deliverable passes", ADDED), "part-of", "record")


def test_the_text_of_a_file_reads_as_the_term_the_file_reads_as(tmp_path: Path) -> None:
    write_term(tmp_path, TERM)
    text = (tmp_path / "terms" / "gate.toml").read_text(encoding="utf-8")
    assert parse_term(text, "terms/gate.toml") == read_term(tmp_path, "gate")


def test_a_text_that_is_no_toml_is_refused_naming_its_source() -> None:
    with pytest.raises(TermFileError, match=re.escape("terms/gate.toml holds no term")):
        parse_term("name = ", "terms/gate.toml")


def test_a_text_with_a_key_the_model_does_not_take_is_refused_naming_its_source() -> None:
    text = 'name = "gate"\nmeaning = "m"\nadded = 2026-01-01T00:00:00+00:00\nmood = "x"\n'
    with pytest.raises(TermFileError, match=re.escape("terms/gate.toml holds no term")):
        parse_term(text, "terms/gate.toml")
