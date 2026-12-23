"""A synthetic record of Story files for make bench, written through the store as commands write.

Its five questions, four of fgraph about --through across several edges and fgraph graph,
are the argv that ask it.
Nothing runs at import.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from flowgraph.criterion.model import Scenario
from flowgraph.knowledge.model import DECISION, KnowledgeLine, make_knowledge_line
from flowgraph.store.store import Store, open_files
from flowgraph.story import STORY
from flowgraph.task.id import make_task_id
from flowgraph.task.model import make_task
from flowgraph.term.model import make_term, relate
from flowgraph.term.relation import RelationKind
from flowgraph.work_item.id import make_work_item_id, work_item_id_text
from flowgraph.work_item.model import append_task, make_work_item, noted_work_item
from flowgraph.work_item.moves import started_work_item

CHAIN = 50
TERMS = 20


@dataclass(frozen=True)
class Questions:
    """The argv of the five questions: about --through four times, and graph, on a record."""

    waits: tuple[str, ...]
    touched: tuple[str, ...]
    rules: tuple[str, ...]
    graph: tuple[str, ...]
    term: tuple[str, ...]


def synthetic_record(
    directory: Path, files: int = 1500, now: datetime = datetime(2026, 1, 1, tzinfo=UTC)
) -> Questions:
    """Write a synthetic record of that many Story files under directory and return its questions.

    Raises ValueError when the count is below 50 or not a multiple of 50.
    """
    if files < CHAIN or files % CHAIN:
        raise ValueError(f"{files} files: the record is chains of {CHAIN}, a multiple of it")
    store = open_files(_make_record(directory))
    _save_terms(store, now)
    for number in range(1, files + 1):
        _save_story(store, number, now)
    return Questions(
        ("about", "S-0050", "--through"),
        ("about", "S-0045#1", "--through"),
        ("about", "src/m40.py", "--through"),
        ("graph",),
        ("about", "term01", "--through"),
    )


def _make_record(directory: Path) -> Path:
    """The .fgraph directory of the synthetic record, made under directory."""
    record = directory / ".fgraph"
    record.mkdir(parents=True)
    return record


def _save_terms(store: Store, now: datetime) -> None:
    """Save the twenty terms, each part of the next one."""
    names = [f"term{k:02d}" for k in range(1, TERMS + 1)]
    for index, name in enumerate(names):
        term = make_term(name, f"a synthetic term {index + 1}", now)
        if index + 1 < TERMS:
            term = relate(term, RelationKind.PART_OF, names[index + 1])
        store.terms.save_term(term)


def _save_story(store: Store, number: int, now: datetime) -> None:
    """Save the Story of that number with its chain, its Task and line every fifth, its start."""
    item = make_work_item(
        make_work_item_id(STORY, number),
        f"synthetic story {number}",
        Scenario("a state", "an action", "another"),
        "",
        now,
        depends_on=(make_work_item_id(STORY, number - 1),) if number % CHAIN != 1 else (),
    )
    if number % 5 == 0:
        item = append_task(
            item,
            make_task(
                make_task_id(number // 5),
                "change a module",
                f"changed: src/m{(number - 5) % CHAIN}.py holds it",
                "",
                now,
            ),
        )
        item = noted_work_item(item, _line_of(number, now))
    if number % CHAIN == 0:
        item = started_work_item(item, now)
    store.save_work_item(item)


def _line_of(number: int, now: datetime) -> KnowledgeLine:
    """The decision of that Story: about a term, governing its file, superseding five back."""
    supersedes = (
        (f"{work_item_id_text(make_work_item_id(STORY, number - 5))}#1",)
        if number % 10 == 0
        else ()
    )
    return make_knowledge_line(
        DECISION,
        f"rule {number}",
        now,
        about=(f"term{(number // 5) % TERMS + 1:02d}",),
        governs=(f"src/m{number % CHAIN}.py",),
        supersedes=supersedes,
    )
