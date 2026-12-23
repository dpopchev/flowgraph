"""The knowledge tables of an item file: one table per line, with its kind, text and time."""

from typing import Literal, assert_never

from pydantic import BaseModel, ConfigDict

from flowgraph.held.held_time import HeldTime
from flowgraph.knowledge import (
    DECISION,
    DEVIATION,
    FINDING,
    KnowledgeLine,
    kind_name,
    make_knowledge_line,
    make_mark,
    mark_name,
)
from flowgraph.side import TermOf


class KnowledgeFile(BaseModel):
    """One table of the knowledge of a work item file: a line, with its kind, text and time."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["finding", "decision", "deviation"]
    text: str
    noted: HeldTime
    mark: Literal["standing", "open"] | None = None
    side: TermOf | None = None
    about: list[str] = []
    governs: list[str] = []
    supersedes: list[str] = []


def knowledge_primitives(line: KnowledgeLine) -> dict[str, object]:
    """The knowledge line as the primitives its table holds.

    Its mark, side, terms, files and the refs of the lines it supersedes are held only if any.
    """
    mark = {"mark": mark_name(line.mark)} if mark_name(line.mark) else {}
    side = {"side": line.side} if line.side else {}
    about = {"about": list(line.about)} if line.about else {}
    governs = {"governs": list(line.governs)} if line.governs else {}
    supersedes = {"supersedes": list(line.supersedes)} if line.supersedes else {}
    head = {"kind": kind_name(line.kind), "text": line.text, "noted": line.noted}
    return {**head, **mark, **side, **about, **governs, **supersedes}


def knowledge_held(held: KnowledgeFile) -> KnowledgeLine:
    """The knowledge line a validated table holds, built through its constructor."""
    about = tuple(held.about)
    governs = tuple(held.governs)
    mark = make_mark(held.mark)
    rest = (about, governs, mark, tuple(held.supersedes), held.side.value if held.side else "")
    match held.kind:
        case "finding":
            return make_knowledge_line(FINDING, held.text, held.noted, *rest)
        case "decision":
            return make_knowledge_line(DECISION, held.text, held.noted, *rest)
        case "deviation":
            return make_knowledge_line(DEVIATION, held.text, held.noted, *rest)
        case _ as unreachable:
            assert_never(unreachable)
