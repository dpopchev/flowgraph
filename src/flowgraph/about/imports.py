"""The names a Python module imports and the names it binds at its top level (S-0390).

Pure: the source is given as text, and a source that is not valid Python raises SyntaxError.
"""

import ast
from dataclasses import dataclass

from flowgraph.about.source import tree_of


@dataclass(frozen=True)
class Import:
    """A name taken by `from MODULE import NAME as LOCAL`: the module as written, the number of
    leading dots of a relative one, the name in that module and the name it has here."""

    module: str
    level: int
    name: str
    local: str


@dataclass(frozen=True)
class Bound:
    """What a module holds: every name it takes with from-import, at any depth, and the names it
    binds at its top level, as classes, functions, aliases and assigned names."""

    imports: tuple[Import, ...]
    defined: frozenset[str]


def _bound(node: ast.stmt) -> list[str]:
    """The names a statement of the top level binds."""
    if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
        return [node.name]
    if isinstance(node, ast.TypeAlias):
        return [node.name.id]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    if isinstance(node, ast.Assign):
        return [each.id for each in node.targets if isinstance(each, ast.Name)]
    return []


def bound_of(source: str) -> Bound:
    """The from-imports of the source and the names it binds at its top level."""
    tree = tree_of(source)
    taken = tuple(
        Import(node.module or "", node.level, each.name, each.asname or each.name)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for each in node.names
        if each.name != "*"
    )
    return Bound(taken, frozenset(name for node in tree.body for name in _bound(node)))
