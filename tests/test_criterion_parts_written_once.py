"""The parts of a criterion are the members of one Enum, CriterionPart, read from the source.

A module holds a part as a quoted word only where a file or a printed document needs the word of
its key: a quoted part in a tuple, a constant, a comparison, a call or the key of the table that
maps a part to its text is the Enum written out again, and fails here naming the line. Words as
test, answer, when and then are common ones, so each module that names a word for another reason
is listed with that word in ALLOWED, and any other module of the source is read for all eighteen.
"""

import ast
import json

import pytest
import tomli_w

from flowgraph.criterion import (
    CriterionPart,
    criterion_compared,
    criterion_parts,
    make_comparison,
    make_scenario,
)
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

WORDS = frozenset(part.value for part in CriterionPart)


def found(source: str, words: frozenset[str] = WORDS) -> list[int]:
    """The lines that write one of the words as a quoted word, the key of a dict among them."""
    keyed = {
        key.lineno
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Dict)
        for key in node.keys
        if isinstance(key, ast.Constant) and key.value in words
    }
    return sorted(keyed | set(written(source, words)))


def in_modules(*names: str) -> dict[str, list[int]]:
    """The lines that write a part in each of the modules under src/flowgraph, by module."""
    result = {name: found((PACKAGE / name).read_text(encoding="utf-8")) for name in names}
    return {name: lines for name, lines in result.items() if lines}


def test_criterion_part_holds_the_eighteen_words_in_the_order_show_prints_them() -> None:
    assert list(CriterionPart) == [
        "given",
        "when",
        "then",
        "observed",
        "expected",
        "steps",
        "test",
        "seen_on",
        "hypothesis",
        "decision",
        "answer",
        "trigger",
        "impact",
        "response",
        "options",
        "measures",
        "invariants",
        "cases",
    ]


def test_a_part_is_the_str_a_line_a_json_document_and_a_toml_file_write() -> None:
    assert f"{CriterionPart.SEEN_ON}" == "seen_on"
    assert {CriterionPart.GIVEN: "a"} == {"given": "a"}
    assert json.dumps({CriterionPart.GIVEN: "a"}) == '{"given": "a"}'
    assert tomli_w.dumps({CriterionPart.CASES: [{"input": "a"}]}) == tomli_w.dumps(
        {"cases": [{"input": "a"}]}
    )
    assert CriterionPart.SEEN_ON.replace("_", "-") == "seen-on"


def test_the_parts_a_criterion_is_stated_in_are_the_members_by_name() -> None:
    assert criterion_parts(make_scenario("g", "w", "t")) == {"given": "g", "when": "w", "then": "t"}
    assert list(criterion_parts(make_scenario("g", "w", "t"))) == [
        CriterionPart.GIVEN,
        CriterionPart.WHEN,
        CriterionPart.THEN,
    ]
    assert list(criterion_compared(make_comparison(["a", "b"], ["m", "n"]))) == [
        CriterionPart.OPTIONS,
        CriterionPart.MEASURES,
    ]


def test_a_quoted_part_is_found_in_a_tuple_a_comparison_a_call_a_dict_key_and_a_subscript() -> None:
    source = (
        "a = ('given', 'when')\nb = x == 'test'\nc = said('then', t)\nd = {'steps': 1}\n"
        "e = x['cases']\n"
    )
    assert found(source) == [1, 2, 3, 4, 5]


def test_a_member_a_docstring_and_a_word_inside_a_text_are_no_quoted_part() -> None:
    source = (
        '"""A given."""\npart = CriterionPart.GIVEN\nsay = "the given of a story"\n'
        'bucket: Literal["test"]\n'
    )
    assert found(source) == []


def test_the_criterion_package_writes_no_part() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in (PACKAGE / "criterion").glob("*.py")
        if path.name != "part.py"
    )
    assert in_modules(*names) == {}
