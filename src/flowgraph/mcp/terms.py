"""The terms of fgraph mcp: the tools that list the terms of a record and relate two of them.

Each is the command of its name run in the directory the call names (the decision of S-0187,
2026-11-30). A term itself is written by the add of a term (src/flowgraph/mcp/adds.py, S-0185).
the tool terms gives the JSON list fgraph terms --format json prints; a relation is written, or
with remove taken back, on main alone, and fgraph refuses one on the branch of a work item, which
the call gives back as a tool error.
"""

from typing import ClassVar

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments
from flowgraph.mcp.words import CategoryWord
from flowgraph.term import KINDS


class RelateArguments(ToolArguments):
    """The arguments of relate: the term it starts from, the kind, the term it ends on."""

    words: ClassVar[dict[str, str]] = {"first": "name", "kind": "kind", "second": "name"}

    first: str = Field(description="the term it starts from")
    kind: str = Field(
        description=f"the kind of relation: {', '.join(KINDS)} or a term of the category relation"
    )
    second: str = Field(description="the term it ends on")
    remove: bool = Field(default=False, description="take the relation back")


class TermsArguments(ToolArguments):
    """The arguments of terms: the names of the terms to list alone, every term for none."""

    words: ClassVar[dict[str, str]] = {"names": "name"}

    names: list[str] = Field(
        default_factory=list, description="the terms to list; every term for none"
    )
    category: CategoryWord | None = Field(
        default=None, description="only this category: workflow, activity, actor or relation"
    )


def _terms(given: TermsArguments) -> list[str]:
    kept = [] if given.category is None else [f"--category={given.category}"]
    if not given.names:
        return ["terms", "--format", "json", *kept]
    return ["terms", "--format", "json", *kept, "--", *given.names]


def _relate(given: RelateArguments) -> list[str]:
    flag = ["--remove"] if given.remove else []
    return ["relate", *flag, "--", given.first, given.kind, given.second]


TERM_TOOLS = (
    Tool(
        "terms",
        "List the terms of the record, each with its name, means, is_a, part_of, side and "
        "relations; with names, only those terms",
        TermsArguments,
        _terms,
    ),
    Tool(
        "relate",
        "Relate a term to another: is-a, part-of or a term of the category relation; with remove "
        "take the relation back",
        RelateArguments,
        _relate,
    ),
)
