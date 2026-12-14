"""The pieces every parser of a command is built from: the commands a parser holds and a command.

A command carries a help option of its own, named once here.
"""

import argparse
import textwrap
from typing import Protocol

# The options that ask for help.
HELP = ("-h", "--help")


class WholeWordsFormatter(argparse.HelpFormatter):
    """A help formatter that wraps at spaces only, so a hyphenated word stays on one line."""

    def _split_lines(self, text: str, width: int) -> list[str]:
        text = self._whitespace_matcher.sub(" ", text).strip()
        return textwrap.wrap(text, width, break_on_hyphens=False)

    def _fill_text(self, text: str, width: int, indent: str) -> str:
        text = self._whitespace_matcher.sub(" ", text).strip()
        return textwrap.fill(
            text, width, initial_indent=indent, subsequent_indent=indent, break_on_hyphens=False
        )


class Commands(Protocol):
    """The commands a parser holds, as argparse makes them: each is added as a parser of its own."""

    def add_parser(
        self,
        name: str,
        *,
        help: str,
        add_help: bool,
        color: bool,
        description: str | None = None,
    ) -> argparse.ArgumentParser: ...


def new_command(
    parsers: Commands, name: str, summary: str, description: str | None = None
) -> argparse.ArgumentParser:
    """A command of that name under the parsers, with its help option and its description.

    The help option only marks the call: `run` writes the help through its own writer, where
    argparse's built-in one prints and exits. Color is off so the help is the same text on
    every stream. The description, when given, is the text the help of the command prints first.
    """
    made = parsers.add_parser(
        name, help=summary, add_help=False, color=False, description=description
    )
    made.add_argument(*HELP, action="store_true", help="show the help of this command and exit")
    return made
