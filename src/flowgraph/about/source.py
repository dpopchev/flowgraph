"""The text of a file read for one run, with its syntax tree parsed the first time it is asked for.

The shell of a command makes each text a Source with the parse it is given; every reader of the
core asks tree_of, so a file is parsed once however many readers walk it. A Source lives as long
as the run that made it: nothing is kept between two runs, and no reader changes a tree.
"""

import ast
from collections.abc import Callable

type Parse = Callable[[str], ast.Module]


class Source(str):
    """A text that keeps its syntax tree once asked: the tree, or the SyntaxError or ValueError."""

    _parse: Parse
    _tree: ast.Module | None
    _error: SyntaxError | ValueError | None

    def __new__(cls, text: str, parse: Parse = ast.parse) -> Source:
        made = super().__new__(cls, text)
        made._parse = parse
        made._tree = None
        made._error = None
        return made

    def tree(self) -> ast.Module:
        """The tree of the text, parsed the first time; the error of a text that is not Python."""
        if self._error is not None:
            raise self._error
        if self._tree is None:
            try:
                self._tree = self._parse(str(self))
            except (SyntaxError, ValueError) as error:
                self._error = error
                raise
        return self._tree


def tree_of(source: str) -> ast.Module:
    """The tree of the source: the one a Source holds, else a fresh parse of the text."""
    return source.tree() if isinstance(source, Source) else ast.parse(source)
