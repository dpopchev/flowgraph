"""The types of a Python source, with their bases and fields (S-0294)."""

import pytest

from flowgraph.about.model import ModelField, ModelMember, ModelType, types_of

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


ENUM = "from enum import Enum\n\n\nclass Priority(Enum):\n    HIGH = 'high'\n    LOW = 'low'\n"


def test_an_enum_lists_each_member_by_name_and_the_text_of_its_literal_value() -> None:
    assert types_of(ENUM) == [
        ModelType(
            "Priority",
            ("Enum",),
            (),
            (ModelMember("HIGH", "'high'"), ModelMember("LOW", "'low'")),
        )
    ]


def test_an_enum_with_no_member_lists_none() -> None:
    assert types_of("from enum import Enum\n\n\nclass Empty(Enum):\n    pass\n") == [
        ModelType("Empty", ("Enum",), (), ())
    ]


def test_a_member_whose_value_is_no_literal_has_no_value() -> None:
    source = "from enum import Enum\n\n\nclass Sign(Enum):\n    NEG = -1\n    AUTO = auto()\n"
    assert types_of(source) == [
        ModelType("Sign", ("Enum",), (), (ModelMember("NEG", None), ModelMember("AUTO", None)))
    ]


def test_an_enum_is_known_by_a_base_written_as_the_enum_module_writes_it() -> None:
    source = "import enum\n\n\nclass Size(enum.IntEnum):\n    S = 1\n"
    assert types_of(source) == [ModelType("Size", ("enum.IntEnum",), (), (ModelMember("S", "1"),))]


def test_an_enum_imported_under_another_name_is_an_enum() -> None:
    source = "from enum import StrEnum as Word\n\n\nclass Verb(Word):\n    GO = 'go'\n"
    assert types_of(source) == [ModelType("Verb", ("Word",), (), (ModelMember("GO", "'go'"),))]


def test_a_subclass_of_a_local_enum_is_an_enum() -> None:
    source = ENUM + "\n\nclass Urgent(Priority):\n    TOP = 'top'\n"
    assert types_of(source)[1] == ModelType(
        "Urgent", ("Priority",), (), (ModelMember("TOP", "'top'"),)
    )


def test_a_class_that_is_no_enum_has_no_member() -> None:
    source = "class Ticket:\n    total: int\n    kind = 'x'\n"
    assert types_of(source) == [ModelType("Ticket", (), (ModelField("total", "int"),), ())]


def test_a_name_starting_with_an_underscore_is_no_member() -> None:
    source = "from enum import Enum\n\n\nclass Color(Enum):\n    _ignore_ = 'x'\n    RED = 'r'\n"
    assert types_of(source) == [ModelType("Color", ("Enum",), (), (ModelMember("RED", "'r'"),))]
