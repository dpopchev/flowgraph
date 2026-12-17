"""The criterion of S-0344: fgraph terms prints the category of a term and lists one category.

Run end to end as a process on a record in a temporary directory: the terms invoice, credit-note
and invoice-line and the term gate of the process. The texts held for a record with no category
are those the code printed before the category was built.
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
    ("add", "term", "invoice-line", "--means", "one item of an invoice"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("relate", "credit-note", "is-a", "invoice"),
    ("relate", "invoice-line", "part-of", "invoice"),
)
GIVEN = (
    ("amend", "invoice", "--category", "actor"),
    ("amend", "invoice-line", "--category", "activity"),
)

TEXT = (
    "project (3)\n  credit-note  an invoice that refunds an earlier one\n"
    "  invoice  a bill issued to a customer\n  invoice-line  one item of an invoice\n"
    "process (1)\n  gate  a check before a landing\n"
)
JSON = (
    '[\n  {\n    "is_a": [\n      "invoice"\n    ],\n'
    '    "means": "an invoice that refunds an earlier one",\n    "name": "credit-note",\n'
    '    "part_of": [],\n    "side": "project"\n  },\n  {\n    "is_a": [],\n'
    '    "means": "a check before a landing",\n    "name": "gate",\n    "part_of": [],\n'
    '    "side": "process"\n  },\n  {\n    "is_a": [],\n'
    '    "means": "a bill issued to a customer",\n    "name": "invoice",\n    "part_of": [],\n'
    '    "side": "project"\n  },\n  {\n    "is_a": [],\n'
    '    "means": "one item of an invoice",\n    "name": "invoice-line",\n    "part_of": [\n'
    '      "invoice"\n    ],\n    "side": "project"\n  }\n]\n'
)
MERMAID = (
    "flowchart TD\n"
    '  t_credit_note["credit-note"]\n  t_gate["gate"]\n  t_invoice["invoice"]\n'
    '  t_invoice_line["invoice-line"]\n'
    "  t_credit_note -->|is-a| t_invoice\n  t_invoice_line -->|part-of| t_invoice\n"
)
SHOW = (
    "invoice\n  means  a bill issued to a customer\n  kinds  credit-note\n"
    "  parts  invoice-line\n  added  2026-01-01 UTC\n"
)
SHOW_JSON = (
    '{\n  "added": "2026-01-01T00:00:00+00:00",\n  "is_a": [],\n  "items": [],\n'
    '  "kind": "term",\n  "kinds": [\n    "credit-note"\n  ],\n  "knowledge": [],\n'
    '  "meaning": "a bill issued to a customer",\n  "name": "invoice",\n  "part_of": [],\n'
    '  "parts": [\n    "invoice-line"\n  ]\n}\n'
)


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """A record of the four terms and their two relations, none with a category."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


@pytest.fixture
def record(plain: Path) -> Path:
    """The same record with invoice an actor and invoice-line an activity."""
    for argv in GIVEN:
        run(plain, *argv)
    return plain


@pytest.mark.parametrize(
    ("argv", "whole"),
    [
        (("terms",), TEXT),
        (("terms", "--format", "json"), JSON),
        (("terms", "--format", "mermaid"), MERMAID),
        (("show", "invoice"), SHOW),
        (("show", "invoice", "--format", "json"), SHOW_JSON),
        (("about", "invoice"), SHOW),
    ],
    ids=["text", "json", "mermaid", "show", "show-json", "about"],
)
def test_a_record_with_no_category_prints_the_whole_text_it_printed_before(
    plain: Path, argv: tuple[str, ...], whole: str
) -> None:
    assert run(plain, *argv) == whole


def test_a_listing_with_no_term_of_any_category_asked_alone_is_as_before(plain: Path) -> None:
    assert run(plain, "terms", "gate", "invoice") == (
        "project (1)\n  invoice  a bill issued to a customer\n"
        "process (1)\n  gate  a check before a landing\n"
    )


def test_the_text_prints_the_category_in_brackets_after_the_meaning(record: Path) -> None:
    assert run(record, "terms") == (
        "project (3)\n  credit-note  an invoice that refunds an earlier one\n"
        "  invoice  a bill issued to a customer  (actor)\n"
        "  invoice-line  one item of an invoice  (activity)\n"
        "process (1)\n  gate  a check before a landing\n"
    )


def test_the_json_holds_the_key_category_only_for_a_term_that_has_one(record: Path) -> None:
    held: list[dict[str, Any]] = json.loads(run(record, "terms", "--format", "json"))
    assert {each["name"]: each.get("category") for each in held} == {
        "credit-note": None,
        "gate": None,
        "invoice": "actor",
        "invoice-line": "activity",
    }


def test_the_json_of_a_term_with_a_category_has_its_other_keys_as_before(record: Path) -> None:
    held: list[dict[str, Any]] = json.loads(run(record, "terms", "--format", "json", "invoice"))
    assert held == [
        {
            "is_a": [],
            "means": "a bill issued to a customer",
            "name": "invoice",
            "part_of": [],
            "side": "project",
            "category": "actor",
        }
    ]


def test_the_mermaid_node_of_a_term_ends_in_its_category_as_a_class(record: Path) -> None:
    assert run(record, "terms", "--format", "mermaid") == (
        "flowchart TD\n"
        '  t_credit_note["credit-note"]\n  t_gate["gate"]\n  t_invoice["invoice"]:::actor\n'
        '  t_invoice_line["invoice-line"]:::activity\n'
        "  t_credit_note -->|is-a| t_invoice\n  t_invoice_line -->|part-of| t_invoice\n"
    )


def test_one_category_is_listed_alone_in_text(record: Path) -> None:
    assert run(record, "terms", "--category", "actor") == (
        "project (1)\n  invoice  a bill issued to a customer  (actor)\n"
    )


def test_one_category_is_listed_alone_in_json(record: Path) -> None:
    held: list[dict[str, Any]] = json.loads(
        run(record, "terms", "--category", "activity", "--format", "json")
    )
    assert [(each["name"], each["category"]) for each in held] == [("invoice-line", "activity")]


def test_one_category_is_listed_alone_in_mermaid_with_no_edge_to_an_undrawn_term(
    record: Path,
) -> None:
    assert run(record, "terms", "--category", "actor", "--format", "mermaid") == (
        'flowchart TD\n  t_invoice["invoice"]:::actor\n'
    )


def test_a_category_cuts_the_names_given_beside_it(record: Path) -> None:
    assert run(record, "terms", "--category", "actor", "invoice", "gate", "invoice-line") == (
        "project (1)\n  invoice  a bill issued to a customer  (actor)\n"
    )


def test_a_category_no_term_has_says_so_in_text_and_exits_0(record: Path) -> None:
    outcome = fgraph(["terms", "--category", "relation"], record)
    assert (outcome.status, outcome.out) == (0, "no terms of the category relation in the record\n")


def test_a_category_no_term_has_is_an_empty_list_in_json(record: Path) -> None:
    assert run(record, "terms", "--category", "relation", "--format", "json") == "[]\n"


def test_a_category_no_term_has_is_the_header_alone_in_mermaid(record: Path) -> None:
    assert run(record, "terms", "--category", "relation", "--format", "mermaid") == (
        "flowchart TD\n"
    )


def test_a_word_outside_the_four_is_refused_with_exit_2_naming_them(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    capfd.readouterr()
    status = fgraph(["terms", "--category", "thing"], record).status
    assert (status, capfd.readouterr().err.splitlines()[-1]) == (
        2,
        "fgraph terms: error: argument --category: invalid choice: 'thing' "
        "(choose from 'workflow', 'activity', 'actor', 'relation')",
    )


def test_show_prints_the_category_on_a_line_of_its_own_in_text(record: Path) -> None:
    assert run(record, "show", "invoice") == (
        "invoice\n  means  a bill issued to a customer\n  category  actor\n"
        "  kinds  credit-note\n  parts  invoice-line\n  added  2026-01-01 UTC\n"
    )


def test_show_holds_the_key_category_in_json(record: Path) -> None:
    shown: dict[str, Any] = json.loads(run(record, "show", "invoice", "--format", "json"))
    assert shown["category"] == "actor"


def test_show_of_a_term_with_none_holds_no_key_category_in_json(record: Path) -> None:
    shown: dict[str, Any] = json.loads(run(record, "show", "credit-note", "--format", "json"))
    assert "category" not in shown


def test_about_holds_the_key_category_in_json(record: Path) -> None:
    held: dict[str, Any] = json.loads(run(record, "about", "invoice", "--format", "json"))
    assert held["category"] == "actor"


def test_about_of_a_term_with_none_holds_no_key_category_in_json(record: Path) -> None:
    held: dict[str, Any] = json.loads(run(record, "about", "credit-note", "--format", "json"))
    assert "category" not in held


def test_amending_the_meaning_of_a_term_keeps_its_category(record: Path) -> None:
    run(record, "amend", "invoice", "--means", "a new bill")
    assert run(record, "terms", "invoice") == "project (1)\n  invoice  a new bill  (actor)\n"


def test_relating_a_term_keeps_its_category(record: Path) -> None:
    run(record, "relate", "invoice", "is-a", "gate")
    assert run(record, "terms", "invoice") == (
        "project (1)\n  invoice  a bill issued to a customer  (actor)\n"
    )


def test_about_prints_the_category_on_a_line_of_its_own_in_text(record: Path) -> None:
    assert run(record, "about", "invoice") == (
        "invoice\n  means  a bill issued to a customer\n  category  actor\n"
        "  kinds  credit-note\n  parts  invoice-line\n  added  2026-01-01 UTC\n"
    )
