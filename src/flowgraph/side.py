"""The two sides a term or a knowledge line may be on: the project and the process, held once here.

This module imports nothing of the term package nor of the knowledge package, so both read it
without a cycle between them.
"""

from enum import StrEnum


class TermOf(StrEnum):
    """The side of a term or of a knowledge line, each its word as the record writes it."""

    PROJECT = "project"
    PROCESS = "process"


# The words of the sides, in the order the record lists them.
SIDES = tuple(side.value for side in TermOf)
