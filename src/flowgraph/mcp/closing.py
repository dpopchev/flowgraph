"""The closing of fgraph mcp: the tools a coordinator lands a work item and answers its closing by.

Each is the command of the same name run on main. No tool takes the approval of a landing: under
development.approver = developer the landing is refused saying it waits for the developer (HELD of
src/flowgraph/development/approval.py), who approves it with fgraph land ID --approved on the
command line (the decision of F-0022).
"""

from typing import Literal

from pydantic import Field

from flowgraph.mcp.moves import ItemArguments
from flowgraph.mcp.tools import Tool


class LandArguments(ItemArguments):
    """The arguments of land: the message of the commit the landing makes."""

    message: str | None = Field(
        default=None,
        description="the commit message; needed by merge-commit, squash",
    )
    decision: str | None = None
    answer: str | None = None
    about: list[str] = Field(default_factory=list)
    governs: list[str] = Field(default_factory=list)


class VerifyArguments(ItemArguments):
    """The arguments of verify: the answer of the closing and the text that backs it."""

    answer: Literal["yes", "no"] = Field(description="yes when the criterion holds")
    text: str = Field(description="what its criterion printed")


def _land(given: LandArguments) -> list[str]:
    return [
        "land",
        given.id,
        *([f"--message={given.message}"] if given.message is not None else []),
        *([f"--decision={given.decision}"] if given.decision is not None else []),
        *([f"--answer={given.answer}"] if given.answer is not None else []),
        *[f"--about={term}" for term in given.about],
        *[f"--governs={path}" for path in given.governs],
    ]


def _verify(given: VerifyArguments) -> list[str]:
    return ["verify", given.id, f"--{given.answer}={given.text}"]


CLOSING_TOOLS = (
    Tool(
        "land",
        "Land a work item on main; approval is given on the command line alone, or by a pull "
        "request's merge",
        LandArguments,
        _land,
    ),
    Tool(
        "verify",
        "Keep the answer of a completed work item; a no files a Bug",
        VerifyArguments,
        _verify,
    ),
)
