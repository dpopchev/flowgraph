"""The model of a term in the text and in the JSON of about (S-0294)."""

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.about.document import about_json
from flowgraph.about.links import TermLinks
from flowgraph.about.model import ModelField, ModelMember, ModelType
from flowgraph.about.modelled import ModelFile
from flowgraph.about.text import term_about_text

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
ENTITY = ModelType("Entity", (), ())
ORDER = ModelType(
    "Order", ("Entity", "Generic[T]"), (ModelField("total", "int"), ModelField("lines", "list"))
)


def links(*model: ModelFile) -> TermLinks:
    """A term with no item, no line and no file, and the model given."""
    return TermLinks("order", "a request", NOW, (), (), [], [], model=list(model))


def test_one_type_prints_the_heading_with_its_count_and_one_line() -> None:
    text = term_about_text(links(ModelFile("src/order.py", (ENTITY,))))
    assert text == "  model (1)\n    Entity  src/order.py\n"


def test_two_types_print_their_bases_and_their_fields_under_each() -> None:
    text = term_about_text(links(ModelFile("src/order.py", (ENTITY, ORDER))))
    assert text == (
        "  model (2)\n"
        "    Entity  src/order.py\n"
        "    Order(Entity, Generic[T])  src/order.py\n"
        "      total: int\n"
        "      lines: list\n"
    )


def test_the_count_is_that_of_the_types_of_every_module() -> None:
    text = term_about_text(
        links(ModelFile("src/a/order.py", (ENTITY,)), ModelFile("src/b/order.py", (ORDER,)))
    )
    assert text.startswith("  model (2)\n    Entity  src/a/order.py\n    Order(")


def test_an_empty_model_prints_nothing() -> None:
    assert term_about_text(links()) == ""


def test_a_module_with_no_type_prints_nothing() -> None:
    assert term_about_text(links(ModelFile("src/order.py", ()))) == ""


def document(term: TermLinks) -> dict[str, Any]:
    """The JSON the links of a term print, parsed."""
    return json.loads(about_json(term))


def test_the_model_in_the_json_is_the_path_and_the_types_with_bases_and_fields() -> None:
    assert document(links(ModelFile("src/order.py", (ORDER,))))["model"] == [
        {
            "path": "src/order.py",
            "via": None,
            "types": [
                {
                    "name": "Order",
                    "bases": ["Entity", "Generic[T]"],
                    "fields": [
                        {"name": "total", "annotation": "int"},
                        {"name": "lines", "annotation": "list"},
                    ],
                    "members": [],
                }
            ],
        }
    ]


def test_a_type_read_from_a_whole_ends_its_line_with_the_via() -> None:
    text = term_about_text(links(ModelFile("src/order.py", (ENTITY,), "order")))
    assert text == "  model (1)\n    Entity  src/order.py  (via order)\n"


def test_a_type_read_from_a_whole_holds_its_via_in_the_json() -> None:
    assert document(links(ModelFile("src/order.py", (ORDER,), "order")))["model"][0]["via"] == (
        "order"
    )


def test_no_model_is_an_empty_list_in_the_json() -> None:
    assert document(links())["model"] == []


PRIORITY = ModelType(
    "Priority", ("Enum",), (), (ModelMember("HIGH", "'high'"), ModelMember("LOW", None))
)


def test_a_member_prints_its_name_and_its_value_under_its_enum() -> None:
    text = term_about_text(links(ModelFile("src/priority.py", (PRIORITY,))))
    listed = "  model (1)\n    Priority(Enum)  src/priority.py\n      HIGH = 'high'\n      LOW\n"
    assert text == listed
