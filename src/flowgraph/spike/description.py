"""The two lines a Spike's description holds, falsified by: and budget:, and their refusal."""

import re
from enum import StrEnum
from typing import assert_never


class SpikeLine(StrEnum):
    """A line a Spike's description holds, as its word at the start of the line."""

    FALSIFIED = "falsified by:"
    BUDGET = "budget:"


class SpikeDescriptionError(ValueError):
    """A Spike's description that lacks a line falsified by: or budget:; the message names each."""


def _present(description: str, line: SpikeLine) -> bool:
    """True when a line of the description starts with the line's word and holds text after it."""
    pattern = rf"^[ \t]*{re.escape(line.value)}[ \t]*\S"
    return re.search(pattern, description, re.IGNORECASE | re.MULTILINE) is not None


def _how(line: SpikeLine) -> str:
    """The line written as the description holds it, as the refusal shows it."""
    match line:
        case SpikeLine.FALSIFIED:
            return "falsified by: what would show the hypothesis wrong"
        case SpikeLine.BUDGET:
            return "budget: the time or the runs the test takes"
        case _:
            assert_never(line)


def missing_lines(description: str) -> tuple[SpikeLine, ...]:
    """The lines the description lacks, in their order; none when it holds both."""
    return tuple(line for line in SpikeLine if not _present(description, line))


def check_spike_description(description: str) -> None:
    """Raise SpikeDescriptionError naming each line the description lacks and how to write it.

    An empty description lacks both lines. Nothing is raised for a description that holds both.
    """
    lacking = missing_lines(description)
    if not lacking:
        return
    named = " and ".join(f"no {line.value} line" for line in lacking)
    shown = " / ".join(_how(line) for line in lacking)
    raise SpikeDescriptionError(
        f"a Spike's --description has {named}; give each on its own line, as {shown}"
    )
