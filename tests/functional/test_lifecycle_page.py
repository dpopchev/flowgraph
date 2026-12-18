"""docs/lifecycle.md is held to the code: its states, moves and attributes, read both ways.

What the page says is read from the page alone and what the code allows from
tests/functional/lifecycle_code.py, which calls the move functions and reads the fields of the
state classes; no process starts. The links of the page are read by test_page_links.py.
"""

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.feature.state import FeatureState
from flowgraph.task import StateName, TaskState
from flowgraph.work_item import WorkItemState
from flowgraph.work_item.verification import TAKES
from tests.functional.command import fgraph
from tests.functional.lifecycle_code import (
    ABSENT,
    OPTIONAL,
    REQUIRED,
    attribute_kinds,
    code_forms,
    feature_attempts,
    filed_form,
    kinds_ending,
    legal,
    refusal_words,
    refused_in,
    risk_answers,
    spike_answers,
    task_attempts,
    verify_answers,
    work_item_attempts,
)
from tests.functional.page_commands import blocks
from tests.functional.test_readme import section

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
PAGE = ROOT / "docs" / "lifecycle.md"
EDGE = re.compile(r"^\s*(\w+) --> (\w+): (\w+)\s*$")
VERB = re.compile(r"fgraph (\w+)")
ALL = frozenset(StateName)


def page() -> str:
    return PAGE.read_text(encoding="utf-8") if PAGE.is_file() else ""


def opening() -> str:
    """The text above the first level two heading, on one line."""
    return " ".join(page().split("\n## ", 1)[0].split())


def edges(text: str) -> frozenset[tuple[str, str, str]]:
    """The edges of the mermaid fences of the text, each as from, to and the word on it."""
    held = [line for b in blocks(text) if b.fence == "mermaid" for line in b.lines]
    return frozenset(m.groups() for m in map(EDGE.match, held) if m is not None)  # type: ignore[misc]


def table(text: str, first: str) -> list[list[str]]:
    """The cells of each row of the table whose head starts with that cell, the head left out."""
    rows: list[list[str]] = []
    inside = False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0] == first:
            inside = True
        elif inside and line.startswith("|"):
            rows.append(cells)
        elif inside:
            break
    return [row for row in rows if not set(row[0]) <= set("-: ")]


def states_in(cell: str) -> frozenset[StateName]:
    """The states a cell of an attributes table names: `all`, `none` or a list."""
    match cell.strip("` "):
        case "all":
            return ALL
        case "none":
            return frozenset()
        case words:
            return frozenset(StateName(word.strip()) for word in words.split(","))


def attribute_cells(text: str) -> dict[str, dict[StateName, str]]:
    """Each attribute of the attributes table with its kind in each state, as the page says."""
    found: dict[str, dict[StateName, str]] = {}
    for row in table(text, "Attribute"):
        for name in row[0].split(","):
            found[name.strip()] = {
                state: kind
                for kind, cell in zip((REQUIRED, OPTIONAL, ABSENT), row[1:4], strict=True)
                for state in states_in(cell)
            }
    return found


def moves_rows(text: str) -> list[list[str]]:
    """The rows of the moves table: from, to, the command and the states that refuse it."""
    return table(text, "From")


def feature() -> str:
    return section(page(), "A Feature")


def work_item() -> str:
    return section(page(), "A work item")


def a_task() -> str:
    return section(page(), "A Task")


def task_moves() -> dict[tuple[str, str, str], frozenset[str]]:
    """Each move a Task makes, with the states that refuse it."""
    attempts = task_attempts()
    return {
        (f.value, t.value, m.value): frozenset(s.value for s in refused_in(attempts)[m])
        for f, t, m in legal(attempts)
    }


def work_item_moves() -> dict[tuple[str, str, str], frozenset[str]]:
    """Each move a work item makes with the states that refuse it, a Risk's own beside a Story's.

    The move that only a Risk makes, a completion from Backlog, is refused where a Risk refuses.
    """
    story, risk = work_item_attempts(), work_item_attempts(risk=True)
    found = {
        (f.value, t.value, m.value): frozenset(s.value for s in refused_in(story)[m])
        for f, t, m in legal(story)
    }
    for f, t, m in legal(risk):
        found.setdefault(
            (f.value, t.value, m.value), frozenset(s.value for s in refused_in(risk)[m])
        )
    return found


def test_the_opening_before_the_feature_says_what_a_state_a_move_and_an_attribute_are() -> None:
    assert [w for w in ("A state is", "A move is", "An attribute is") if w not in opening()] == []


def test_the_opening_before_the_feature_puts_the_five_states_in_the_four_buckets() -> None:
    said = ("bucket", "backlog", "in-progress", "completed", "removed", "started", "blocked")
    assert [w for w in said if w not in opening()] == []


def test_the_feature_diagram_draws_the_moves_the_code_allows() -> None:
    allowed = frozenset((f.value, t.value, m.value) for f, t, m in legal(feature_attempts()))
    assert edges(feature()) == allowed


def test_the_feature_moves_table_has_a_row_for_each_move_the_code_allows() -> None:
    allowed = frozenset((f.value, t.value, m.value) for f, t, m in legal(feature_attempts()))
    rows = {(r[0], r[1], VERB.search(r[2]).group(1)) for r in moves_rows(feature())}  # type: ignore[union-attr]
    assert rows == allowed


def test_the_feature_moves_table_names_the_states_that_refuse_each_move() -> None:
    said = {
        VERB.search(r[2]).group(1): states_in(r[3])  # type: ignore[union-attr]
        for r in moves_rows(feature())
    }
    assert said == {m.value: s for m, s in refused_in(feature_attempts()).items()}


def test_the_feature_page_gives_each_refusal_of_a_state_in_the_words_of_the_code() -> None:
    held = [w for w in refusal_words(feature_attempts()) if w not in feature()]
    assert held == []


def test_the_feature_attributes_table_names_the_attributes_of_its_states() -> None:
    assert set(attribute_cells(feature())) == set(attribute_kinds(FeatureState))


def test_the_feature_attributes_table_says_where_each_is_required_optional_or_absent() -> None:
    assert attribute_cells(feature()) == attribute_kinds(FeatureState)


def test_the_feature_section_holds_no_table_of_more_than_four_columns() -> None:
    rows = [r for r in feature().splitlines() if r.startswith("|")]
    assert [r for r in rows if len(r.strip("|").split("|")) > 4] == []


def test_the_work_item_diagram_draws_the_moves_the_code_allows() -> None:
    allowed = frozenset(work_item_moves())
    assert edges(work_item()) == allowed


def test_the_work_item_moves_table_has_a_row_for_each_move_with_the_states_that_refuse_it() -> None:
    said = {
        (r[0], r[1], VERB.search(r[2]).group(1)): states_in(r[3])  # type: ignore[union-attr]
        for r in moves_rows(work_item())
    }
    assert said == {k: frozenset(StateName(s) for s in v) for k, v in work_item_moves().items()}


def test_the_work_item_moves_table_marks_the_close_of_a_risk_from_the_backlog() -> None:
    rows = [r for r in moves_rows(work_item()) if r[:2] == ["backlog", "completed"]]
    assert ["Risk" in r[2] for r in rows] == [True]


def test_the_work_item_page_gives_each_refusal_of_a_state_in_the_words_of_the_code() -> None:
    held = [w for w in refusal_words(work_item_attempts()) if w not in work_item()]
    assert held == []


def test_the_work_item_attributes_table_names_the_attributes_of_its_states() -> None:
    assert set(attribute_cells(work_item())) == set(attribute_kinds(WorkItemState))


def test_the_work_item_attributes_table_says_where_each_is_required_optional_or_absent() -> None:
    assert attribute_cells(work_item()) == attribute_kinds(WorkItemState)


def test_the_work_item_section_says_what_differs_with_the_development_off_and_on() -> None:
    said = ("development is off", "trunk mode", "branch mode", "fgraph land")
    assert [w for w in said if w not in " ".join(work_item().split())] == []


def test_the_work_item_section_says_that_verify_is_no_move_of_a_state() -> None:
    assert "(reference.md#fgraph-verify) is no move of a state" in " ".join(work_item().split())


def test_the_work_item_section_holds_no_table_of_more_than_four_columns() -> None:
    rows = [r for r in work_item().splitlines() if r.startswith("|")]
    assert [r for r in rows if len(r.strip("|").split("|")) > 4] == []


def test_the_task_diagram_draws_the_moves_the_code_allows() -> None:
    assert edges(a_task()) == frozenset(task_moves())


def test_the_task_moves_table_has_a_row_for_each_move_with_the_states_that_refuse_it() -> None:
    said = {
        (r[0], r[1], VERB.search(r[2]).group(1)): states_in(r[3])  # type: ignore[union-attr]
        for r in moves_rows(a_task())
    }
    assert said == {k: frozenset(StateName(s) for s in v) for k, v in task_moves().items()}


def test_the_task_page_gives_each_refusal_of_a_state_in_the_words_of_the_code() -> None:
    held = [w for w in refusal_words(task_attempts()) if w not in a_task()]
    assert held == []


def test_the_task_attributes_table_names_the_attributes_of_its_states() -> None:
    assert set(attribute_cells(a_task())) == set(attribute_kinds(TaskState))


def test_the_task_attributes_table_says_where_each_is_required_optional_or_absent() -> None:
    assert attribute_cells(a_task()) == attribute_kinds(TaskState)


def test_the_task_section_says_when_a_task_takes_a_check() -> None:
    said = ("development is on", "development is off", "--check", "--guard", "Spike")
    assert [w for w in said if w not in " ".join(a_task().split())] == []


def test_the_task_section_says_what_refuses_a_completion_beyond_its_state() -> None:
    said = ("exits 0 before its first work commit", "changes none of the files its brief names")
    assert [w for w in said if w not in " ".join(a_task().split())] == []


def test_the_task_section_holds_no_table_of_more_than_four_columns() -> None:
    rows = [r for r in a_task().splitlines() if r.startswith("|")]
    assert [r for r in rows if len(r.strip("|").split("|")) > 4] == []


@dataclass(frozen=True)
class Filed:
    """What the commands of the table of the forms did in an empty git repository."""

    statuses: list[int]
    forms: frozenset[tuple[str, str]]


def forms_rows() -> list[list[str]]:
    """The rows of the table of the forms: the kind, the form and the command of each."""
    return table(section(page(), "The forms of a criterion"), "Kind")


def forms_command(row: list[str]) -> str:
    """The command of a row, between the backticks of its cell."""
    return row[2].strip("` ")


@pytest.fixture(scope="module")
def filed(tmp_path_factory: pytest.TempPathFactory) -> Filed:
    """Each command of the table run in order, in process, after `git init` and `fgraph init`.

    The shell expands the words of a command, as it expands them for the reader, and fgraph runs
    in process on the files of the record, since no test starts it as a process.
    """
    base = tmp_path_factory.mktemp("forms")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=base, check=True)
    made = fgraph(["init"], base, record=False, make_dir=lambda path: path.mkdir())
    statuses = [made.status]
    for row in forms_rows():
        words = forms_command(row).removeprefix("fgraph ")
        expanded = subprocess.run(
            ["sh", "-c", f"printf '%s\\0' {words}"], capture_output=True, text=True, check=True
        ).stdout
        statuses.append(fgraph(expanded.split("\0")[:-1], base).status)
    ids = sorted(path.stem for path in (base / ".fgraph" / "items").glob("*.toml"))
    shown_items = [json.loads(fgraph(["show", i, "--format", "json"], base).out) for i in ids]
    forms = frozenset((item["kind"], filed_form(item["criterion"])) for item in shown_items)
    return Filed(statuses, forms)


def ends() -> str:
    return " ".join(section(page(), "How a work item ends").split())


def ends_rows() -> list[list[str]]:
    """The rows of the table of the ends: the kind, what it ends in, the command, what is kept."""
    return table(section(page(), "How a work item ends"), "Kind")


def test_the_ends_table_has_a_row_for_each_kind_in_the_order_of_the_code() -> None:
    assert [r[0] for r in ends_rows()] == [noun for noun, _ in kinds_ending()]


def test_the_ends_table_gives_a_decision_and_an_answer_to_the_kinds_that_end_in_one() -> None:
    held = {r[0]: "--decision" in r[2] and "--answer" in r[2] for r in ends_rows()}
    assert held == dict(kinds_ending())


def test_the_ends_table_lands_a_spike_with_its_decision_and_its_answer() -> None:
    row = next(r for r in ends_rows() if r[0] == "Spike")
    assert row[2].startswith("`fgraph land ID --decision")


def test_the_ends_table_closes_the_other_kinds_with_a_verify() -> None:
    held = {r[0]: "fgraph verify" in r[2] for r in ends_rows()}
    assert held == {noun: not decided for noun, decided in kinds_ending()}


def test_the_ends_section_lists_the_four_answers_of_a_risk_each_with_what_it_needs() -> None:
    said = re.findall(r"^- `(\w+)`:", section(page(), "How a work item ends"), re.MULTILINE)
    assert set(said) == risk_answers()


def test_the_ends_section_gives_the_answers_of_a_spike_and_of_a_verify() -> None:
    said = (" or ".join(spike_answers()), *(f"--{word}" for word in verify_answers()))
    assert [w for w in said if w not in ends()] == []


def test_the_ends_section_says_that_a_verify_is_refused_for_a_spike_and_a_risk() -> None:
    assert f"{TAKES}: a Spike and a Risk are refused" in ends()


def read(name: str) -> str:
    """The text of a file of the repository, empty when it is not there."""
    path = ROOT / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def test_the_readme_links_the_lifecycle_page_under_documentation() -> None:
    assert "(docs/lifecycle.md)" in section(read("README.md"), "Documentation")


def test_the_quickstart_closes_with_a_read_next_section_that_links_the_lifecycle_page() -> None:
    held = read("docs/quickstart.md").split("\n## ")[-1]
    assert held.startswith("Read next") and "(lifecycle.md)" in held


def test_the_head_of_the_reference_links_the_lifecycle_page() -> None:
    assert "(lifecycle.md)" in "\n".join(read("docs/reference.md").splitlines()[:4])


def test_the_page_the_readme_links_is_plain_ascii() -> None:
    assert page().isascii() and page() != ""


def test_the_page_the_readme_links_holds_only_state_diagrams() -> None:
    held = [b.lines[0].strip() for b in blocks(page()) if b.fence == "mermaid"]
    assert held == ["stateDiagram-v2"] * 3


def test_the_page_the_readme_links_cites_no_id_of_the_record() -> None:
    assert re.findall(r"\b[A-Z]-\d{4}\b", page()) == []


def test_the_forms_table_has_one_row_for_each_of_the_eleven_commands() -> None:
    assert len(forms_rows()) == 11


def test_the_forms_table_names_in_each_command_the_kind_of_its_row() -> None:
    rows = forms_rows()
    assert [(r[0], forms_command(r).split()[2]) for r in rows] == [
        (kind, kind.lower())
        for kind in ("Story",) * 3 + ("Upkeep",) * 3 + ("Bug",) * 2 + ("Spike",) * 2 + ("Risk",)
    ]


def test_each_command_of_the_forms_table_exits_0_as_written(filed: Filed) -> None:
    assert [s for s in filed.statuses if s != 0] == []


def test_the_forms_table_files_each_form_the_code_lets_a_kind_take(filed: Filed) -> None:
    assert filed.forms == code_forms()


# each word of the page and the sentence that says it where the word first stands
FIRST = {
    r"\bcriterion\b": (
        "a criterion, which is what an item states must be true once it is completed"
    ),
    r"\bdecision\b": "a decision being what was decided on it and why",
    r"\bclosed\b": (
        "is closed from the backlog, which is to say completed with a decision and an answer"
    ),
    r"\bdevelopment\b": (
        "the development, the part of fgraph that gives each started work item a branch"
    ),
    r"\bstanding line\b": (
        "is kept as a standing line: a line that holds until a later one replaces it"
    ),
    r"\bworktree\b": (
        "a worktree, which is the checkout of that branch in a folder beside the checkout of main"
    ),
    r"\bbranch mode\b": (
        "in branch mode, a start makes a branch and a worktree, which is the checkout"
    ),
    r"\btrunk mode\b": "in trunk mode there is no branch, and the work is committed on main itself",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
