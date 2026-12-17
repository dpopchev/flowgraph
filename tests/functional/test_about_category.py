"""The category of a term in the JSON of fgraph about, kept by an amend of its meaning and a relate.

Run end to end as a process on a record in a temporary directory: the term invoice, an actor, and
the terms credit-note and gate.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

SCRIPT = (
    ("add", "term", "invoice", "--means", "a bill issued to a customer"),
    ("add", "term", "credit-note", "--means", "an invoice that refunds an earlier one"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("amend", "invoice", "--category", "actor"),
)


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose term invoice is an actor."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


def test_about_holds_the_key_category_in_json(record: Path) -> None:
    held: dict[str, Any] = json.loads(run(record, "about", "invoice", "--format", "json"))
    assert held["category"] == "actor"


def test_about_of_a_term_with_none_holds_no_key_category_in_json(record: Path) -> None:
    held: dict[str, Any] = json.loads(run(record, "about", "credit-note", "--format", "json"))
    assert "category" not in held


def test_amending_the_meaning_of_a_term_keeps_its_category(record: Path) -> None:
    run(record, "amend", "invoice", "--means", "a new bill")
    held: dict[str, Any] = json.loads(run(record, "about", "invoice", "--format", "json"))
    assert (held["meaning"], held["category"]) == ("a new bill", "actor")


def test_relating_a_term_keeps_its_category(record: Path) -> None:
    run(record, "relate", "invoice", "is-a", "gate")
    held: dict[str, Any] = json.loads(run(record, "about", "invoice", "--format", "json"))
    assert (held["is_a"], held["category"]) == (["gate"], "actor")
