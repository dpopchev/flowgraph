"""The deletion of the file of a term: `terms/gate.toml` is removed, and a missing one refused."""

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.term import (
    TermNotFoundError,
    delete_term,
    make_term,
    read_term_names,
    term_file,
    write_term,
)

pytestmark = pytest.mark.edge

TERM = make_term("gate", "a check every deliverable passes", datetime(2026, 1, 1, tzinfo=UTC))


def test_the_file_of_the_term_is_gone(tmp_path: Path) -> None:
    write_term(tmp_path, TERM)
    delete_term(tmp_path, "gate")
    assert not term_file(tmp_path, "gate").exists()


def test_the_name_is_no_longer_in_the_names_of_the_terms(tmp_path: Path) -> None:
    write_term(tmp_path, TERM)
    delete_term(tmp_path, "gate")
    assert read_term_names(tmp_path) == []


def test_a_term_the_record_holds_none_of_is_refused_by_name(tmp_path: Path) -> None:
    with pytest.raises(TermNotFoundError, match=re.escape("no term 'gate' in the record")):
        delete_term(tmp_path, "gate")
