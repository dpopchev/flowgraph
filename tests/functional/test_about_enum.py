"""The criterion of S-0298: fgraph about of a term lists the members of an Enum in its model.

Run end to end on a record in a temporary directory, through the file adapters of the package.
The tests are strict xfails until the members of an Enum are listed.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = [
    pytest.mark.functional,
    pytest.mark.xfail(strict=True, reason="S-0298: the members of an Enum are not listed yet"),
]

PRIORITY_TERM = ["add", "term", "priority", "--means", "a rank of a ticket"]
MODULE = "src/shop/priority.py"
SOURCE = (
    "from enum import Enum\n\n\n"
    'class Priority(Enum):\n    HIGH = "high"\n    LOW = "low"\n\n\n'
    "class Empty(Enum):\n    pass\n\n\n"
    "class Ticket:\n    total: int\n"
)
PRIORITY_TEXT = f"    Priority(Enum)  {MODULE}\n      HIGH = 'high'\n      LOW = 'low'\n"
TICKET_TEXT = f"    Ticket  {MODULE}\n      total: int\n"
PRIORITY = {
    "name": "Priority",
    "bases": ["Enum"],
    "fields": [],
    "members": [{"name": "HIGH", "value": "'high'"}, {"name": "LOW", "value": "'low'"}],
}
EMPTY = {"name": "Empty", "bases": ["Enum"], "fields": [], "members": []}
TICKET = {
    "name": "Ticket",
    "bases": [],
    "fields": [{"name": "total", "annotation": "int"}],
    "members": [],
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A record that holds the term priority, and the module src/shop/priority.py."""
    fgraph(PRIORITY_TERM, tmp_path)
    target = tmp_path / MODULE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(SOURCE, encoding="utf-8")
    return tmp_path


def types_of(about: Outcome) -> list[dict[str, Any]]:
    """The types of the key model of the JSON the command printed."""
    return json.loads(about.out)["model"][0]["types"]


def test_the_text_lists_each_member_of_an_enum_under_its_type(project: Path) -> None:
    about = fgraph(["about", "priority"], project)
    assert (about.status, PRIORITY_TEXT in about.out, TICKET_TEXT in about.out) == (
        0,
        True,
        True,
    )


def test_the_json_lists_each_member_of_an_enum_by_name_and_value(project: Path) -> None:
    about = fgraph(["about", "priority", "--format", "json"], project)
    assert (about.status, types_of(about)[0]) == (0, PRIORITY)


def test_the_json_lists_no_member_for_a_class_that_is_no_enum(project: Path) -> None:
    about = fgraph(["about", "priority", "--format", "json"], project)
    assert (about.status, types_of(about)[2]) == (0, TICKET)


def test_an_enum_with_no_member_is_listed_with_none(project: Path) -> None:
    about = fgraph(["about", "priority", "--format", "json"], project)
    assert (about.status, types_of(about)[1]) == (0, EMPTY)
