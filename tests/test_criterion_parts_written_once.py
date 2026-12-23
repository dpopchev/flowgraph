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
from flowgraph.tracker.new_lines import _PARTS  # pyright: ignore[reportPrivateUsage]
from flowgraph.work_item.amend_criterion import PARTS
from flowgraph.work_item.views import CRITERION_PARTS
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

WORDS = frozenset(part.value for part in CriterionPart)

# A word a module holds that is no part of a criterion, or the name of a field a file or a
# printed document keeps: the destinations of the parser of amend; the alias of a field of a
# held table; the kind decision of a knowledge line, which U-0149 and U-0127 own; the keys of the
# JSON a view prints; the key of a field of a model dumped as it is; the key expected of the
# context of a validation error, which is no part of a criterion.
ALLOWED = {
    "parser/amend.py": {"given", "when", "then", "observed", "expected", "steps", "seen_on"}
    | {"test", "hypothesis"},
    "held/criterion_file.py": {"invariants"},
    "held/file_refusal.py": {"expected"},
    "held/knowledge_file.py": {"decision"},
    "knowledge/model.py": {"decision"},
    "knowledge/words.py": {"decision"},
    "status/show.py": {"decision"},
    "mcp/moves.py": {"decision"},
    "mcp/reads.py": {"decision"},
    "brief/document.py": {"invariants", "cases", "options", "measures"},
    "status/show_document.py": {"invariants", "cases", "options", "measures", "answer"},
    "status/document.py": {"answer"},
    "about/document.py": {"then"},
    "work_item/primitives.py": {"answer"},
    "work_item/detail_file.py": {"cases"},
}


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


def test_the_projection_of_a_work_item_reads_the_options_and_measures_as_members() -> None:
    assert in_modules("work_item/projection.py") == {}


def test_the_views_the_amend_the_held_file_and_the_show_write_no_part() -> None:
    assert in_modules("work_item/views.py", "work_item/amend_criterion.py", "held/file.py") == {}
    shown = (PACKAGE / "status/show.py").read_text(encoding="utf-8")
    assert [line for line in found(shown) if "row.kind" not in shown.splitlines()[line - 1]] == []


def test_the_parts_the_show_prints_are_the_members_but_those_a_detail_holds_apart() -> None:
    assert [str(part) for part in CRITERION_PARTS] == [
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
    ]
    assert all(isinstance(part, CriterionPart) for part in CRITERION_PARTS)
    assert set(CriterionPart) - set(CRITERION_PARTS) == {
        CriterionPart.OPTIONS,
        CriterionPart.MEASURES,
        CriterionPart.INVARIANTS,
        CriterionPart.CASES,
    }


def test_the_parts_each_form_of_criterion_takes_are_members_in_the_order_a_refusal_lists_them() -> (
    None
):
    assert [", ".join(parts) for parts in PARTS.values()] == [
        "given, when, then",
        "observed, expected, steps, seen_on",
        "test",
        "hypothesis, options, measures",
        "trigger, impact, response",
    ]
    assert all(isinstance(part, CriterionPart) for parts in PARTS.values() for part in parts)


def test_the_flag_an_add_line_leaves_as_todo_is_the_part_with_its_underscore_a_hyphen() -> None:
    assert _PARTS["bug"][-1] == CriterionPart.SEEN_ON
    assert in_modules("tracker/new_lines.py", "item/risk_close.py") == {}


def test_no_module_of_the_source_writes_a_part_but_where_a_file_or_a_view_needs_its_word() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if path.relative_to(PACKAGE).as_posix() != "criterion/part.py"
    )
    wrote = {
        name: found((PACKAGE / name).read_text(encoding="utf-8"), WORDS - ALLOWED.get(name, set()))
        for name in names
    }
    assert {name: lines for name, lines in wrote.items() if lines} == {}
