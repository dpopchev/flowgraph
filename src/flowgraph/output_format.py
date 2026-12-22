"""The three formats a command prints, each the word of its --format, held once here.

This module imports nothing of flowgraph, so every package reads it without a cycle between
them. A command takes the formats it names and refuses the others with its own line, so a format
it does not take is a word the command checks, never a member this Enum leaves out.
"""

from enum import StrEnum


class OutputFormat(StrEnum):
    """The formats of --format: the text, the JSON document and the Mermaid chart.

    Only fgraph terms takes the third.
    """

    TEXT = "text"
    JSON = "json"
    MERMAID = "mermaid"
