"""The option a command no longer takes under its old name: refused, naming the new one."""

import argparse
from collections.abc import Sequence
from typing import Any


class _Renamed(argparse.Action):
    """An option that stops the parse with the usage error naming the option that replaces it."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[Any] | None,
        option_string: str | None = None,
    ) -> None:
        """Stop the parse: the option is renamed, it is not kept as an alias."""
        parser.error(f"{option_string} is renamed {self.const}")


def refuse_renamed(parser: argparse.ArgumentParser, old: str, new: str) -> None:
    """Refuse the option `old` of the parser, as renamed `new`, listed in no help nor usage.

    It stands outside every mutually exclusive group, so it is refused before any is checked.
    """
    parser.add_argument(
        old,
        nargs="?",
        action=_Renamed,
        const=new,
        default=argparse.SUPPRESS,
        help=argparse.SUPPRESS,
    )
