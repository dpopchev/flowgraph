"""The small closed sets of the source are each one Enum, read from the source: the parts of a Task,
the kinds of edge of the graph and the answer of a Risk in its held file.

A module holds a word of such a set as a quoted word only where a file or a printed document
needs the word of its key: a quoted word in a tuple, a constant, a comparison or a call is the Enum
written out again, and fails here naming the line. Words as title, output, check, about and
names are common ones, so each set is read in the modules where it lives, never in the whole
source.
"""

import pytest

from flowgraph.across import term_reach
from flowgraph.criterion import RiskAnswer
from flowgraph.edge_kind import EdgeKind
from flowgraph.graph.declared import declared_kind, declared_name, kind_of
from flowgraph.held.criterion_file import AnsweredHazardFile
from flowgraph.item.amend import TASK_PARTS
from flowgraph.task import TaskPart
from flowgraph.work_item.amend import TASK_PARTS as TASK_ONLY_PARTS
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

PART_WORDS = frozenset(part.value for part in TaskPart)
EDGE_WORDS = frozenset(kind.value for kind in EdgeKind)
ANSWER_WORDS = frozenset(answer.value for answer in RiskAnswer)


def in_modules(words: frozenset[str], *names: str) -> dict[str, list[int]]:
    """The lines that write one of the words in each of the modules under src/flowgraph."""
    found = {name: written((PACKAGE / name).read_text(encoding="utf-8"), words) for name in names}
    return {name: lines for name, lines in found.items() if lines}


def test_task_part_holds_title_description_output_check_and_guard_in_that_order() -> None:
    assert list(TaskPart) == ["title", "description", "output", "check", "guard"]


def test_the_parts_an_amend_takes_are_built_from_the_members_of_task_part() -> None:
    assert tuple(TaskPart) == TASK_PARTS
    assert TASK_ONLY_PARTS == (TaskPart.OUTPUT, TaskPart.CHECK, TaskPart.GUARD)


def test_the_amends_of_a_task_write_no_part_of_a_task() -> None:
    assert in_modules(PART_WORDS, "item/amend.py") == {}
    # a work item keeps its title: said("title", ...) names the part of the work item.
    assert in_modules(PART_WORDS - {"title"}, "work_item/amend.py") == {}


def test_edge_kind_holds_the_fifteen_kinds_in_the_order_the_document_lists_them() -> None:
    assert list(EdgeKind) == [
        "under",
        "realizes",
        "task of",
        "depends on",
        "filed during",
        "superseded by",
        "supersedes",
        "amends",
        "is a",
        "part of",
        "relation",
        "about",
        "noted on",
        "governs",
        "names",
    ]
    assert f"{EdgeKind.TASK_OF}" == "task of"


def test_an_edge_a_user_declared_is_told_from_a_fixed_kind_by_its_name() -> None:
    declared = declared_kind("about")
    assert (declared, declared_name(declared), kind_of(declared)) == (
        "relation about",
        "about",
        "relation",
    )
    assert (declared_name(EdgeKind.ABOUT), kind_of(EdgeKind.ABOUT)) == (None, "about")
    assert all(declared_name(kind) is None for kind in EdgeKind)


def test_the_graph_modules_write_no_kind_of_edge() -> None:
    assert (
        in_modules(
            EDGE_WORDS,
            "graph/view.py",
            "graph/read.py",
            "graph/rules.py",
            "graph/declared.py",
            "graph/side.py",
        )
        == {}
    )


def test_the_readers_of_the_edges_write_no_kind_of_edge() -> None:
    assert (
        in_modules(
            EDGE_WORDS,
            "across/term_reach.py",
            "shortfall/terms.py",
            "shortfall/items.py",
            "tracker/__init__.py",
            "about/term.py",
        )
        == {}
    )


def test_a_quoted_kind_of_edge_is_found_in_a_comparison_a_tuple_and_a_dict_of_kinds() -> None:
    source = "a = kind == 'about'\nb = ('is a', 'part of')\nc = {'under': 1}\nd = x['names']\n"
    assert written(source, EDGE_WORDS) == [1, 2, 4]


def test_the_term_reach_keeps_no_constant_of_its_own_for_a_kind_of_edge() -> None:
    assert not {"ABOUT", "IS_A_EDGE", "PART_OF_EDGE"} & set(vars(term_reach))


def test_the_answer_of_a_risk_in_its_held_file_is_risk_answer() -> None:
    assert AnsweredHazardFile.model_fields["answer"].annotation is RiskAnswer
    assert in_modules(ANSWER_WORDS, "held/criterion_file.py") == {}


def test_a_held_risk_answer_that_is_none_of_the_four_is_refused_as_before() -> None:
    held = {"trigger": "t", "impact": "i", "decision": "d", "answer": "done"}
    with pytest.raises(
        ValueError, match="Input should be 'resolved', 'mitigated', 'accepted' or 'occurred'"
    ):
        AnsweredHazardFile.model_validate(held)
