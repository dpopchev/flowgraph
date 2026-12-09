"""The terms of fgraph mcp: the tools that list the terms of a record and relate two of them.

Each is the command of its name run in the directory the call names (the decision of S-0187,
2026-11-30). A term itself is written by the add of a term (src/flowgraph/mcp/adds.py, S-0185).
the tool terms gives the JSON list fgraph terms --format json prints; a relation is written, or
with remove taken back, on main alone, and fgraph refuses one on the branch of a work item, which
the call gives back as a tool error.
"""

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments
from flowgraph.term import KINDS


class RelateArguments(ToolArguments):
    """The arguments of relate: the term that is a kind or a part, the kind, the term it is of."""

    first: str = Field(description="the term that is a kind or a part")
    kind: str = Field(description=f"the kind of relation: {' or '.join(KINDS)}")
    second: str = Field(description="the term it is a kind of or part of")
    remove: bool = Field(default=False, description="take the relation back; both terms stand")


class TermsArguments(ToolArguments):
    """The arguments of terms: the names of the terms to list alone, every term for none."""

    names: list[str] = Field(
        default_factory=list,
        description="the names of the terms to list alone, once each; every term for none",
    )


def _terms(given: TermsArguments) -> list[str]:
    if not given.names:
        return ["terms", "--format", "json"]
    return ["terms", "--format", "json", "--", *given.names]


def _relate(given: RelateArguments) -> list[str]:
    flag = ["--remove"] if given.remove else []
    return ["relate", *flag, "--", given.first, given.kind, given.second]


TERM_TOOLS = (
    Tool(
        "terms",
        "List the terms of the record as one JSON list, each with its name, means, is_a and "
        "part_of, as fgraph terms --format json prints it; with names, only those terms",
        TermsArguments,
        _terms,
    ),
    Tool(
        "relate",
        "Relate a term to another: is-a or part-of, or with remove take that relation back; "
        "it answers with the line fgraph relate prints",
        RelateArguments,
        _relate,
    ),
)
