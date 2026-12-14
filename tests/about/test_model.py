"""The types of a Python source, with their bases and fields (S-0294)."""

import pytest

from flowgraph.about.model import ModelField, ModelType, types_of

pytestmark = pytest.mark.view


def test_a_source_with_no_class_has_no_type() -> None:
    assert types_of("x = 1\n\ndef f() -> None: ...\n") == []


def test_a_class_with_no_base_has_no_base() -> None:
    assert types_of("class Entity:\n    pass\n") == [ModelType("Entity", (), ())]


def test_the_bases_are_the_text_of_each_positional_base() -> None:
    source = "class Order(Entity, Generic[T]):\n    pass\n"
    assert types_of(source) == [ModelType("Order", ("Entity", "Generic[T]"), ())]


def test_a_keyword_of_the_class_line_is_no_base() -> None:
    assert types_of("class Order(Entity, metaclass=Meta):\n    pass\n") == [
        ModelType("Order", ("Entity",), ())
    ]


def test_a_field_is_an_annotated_name_with_or_without_a_default() -> None:
    source = "class Order:\n    total: int\n    lines: list[Line] = []\n"
    assert types_of(source) == [
        ModelType("Order", (), (ModelField("total", "int"), ModelField("lines", "list[Line]")))
    ]


def test_a_plain_assignment_and_a_method_are_no_fields() -> None:
    source = "class Order:\n    kind = 'order'\n\n    def total(self) -> int: ...\n"
    assert types_of(source) == [ModelType("Order", (), ())]


def test_a_nested_class_is_no_type_and_no_field() -> None:
    source = "class Order:\n    class Inner:\n        x: int\n"
    assert types_of(source) == [ModelType("Order", (), ())]


def test_the_types_come_in_the_order_of_the_source() -> None:
    names = [made.name for made in types_of("class B: ...\n\nclass A: ...\n")]
    assert names == ["B", "A"]


def test_a_source_that_is_not_valid_python_raises_a_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        types_of("class (:\n")
