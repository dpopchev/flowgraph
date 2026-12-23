"""The aliases and the public functions of a Python module, read from its text (S-0389).

An alias is a union of names, `A = B | C` or `type A = B | C`. A function is a public one of the
top level; the names of the types in its annotations are kept, a type parameter read as its bound.
Pure: the source is given as text, and a source that is not valid Python raises SyntaxError.
"""

import ast
from dataclasses import dataclass

from flowgraph.about.source import tree_of


@dataclass(frozen=True)
class Alias:
    """A union of names: the name it is given and the names it joins, in their order."""

    name: str
    members: tuple[str, ...]


@dataclass(frozen=True)
class Signature:
    """A public function of a module: its name, its line, the names its parameters are annotated
    with and the names its return is annotated with, each in order of appearance, once."""

    name: str
    line: int
    takes: tuple[str, ...]
    gives: tuple[str, ...]


@dataclass(frozen=True)
class Read:
    """What a module holds: the aliases and the public functions."""

    aliases: tuple[Alias, ...]
    functions: tuple[Signature, ...]


def _names(node: ast.expr | None) -> tuple[str, ...]:
    """The names an annotation holds, in order, once."""
    if node is None:
        return ()
    return tuple(dict.fromkeys(each.id for each in ast.walk(node) if isinstance(each, ast.Name)))


def _union(node: ast.expr) -> bool:
    """Whether the expression is a union of two or more types written with a bar."""
    return isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)


def _alias(node: ast.stmt) -> Alias | None:
    """The alias a statement declares, None for any other statement."""
    if isinstance(node, ast.TypeAlias) and _union(node.value):
        return Alias(node.name.id, _names(node.value))
    if (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and _union(node.value)
    ):
        return Alias(node.targets[0].id, _names(node.value))
    return None


def _bound(
    node: ast.FunctionDef | ast.AsyncFunctionDef, wanted: tuple[str, ...]
) -> tuple[str, ...]:
    """The names, a type parameter of the function replaced by the names of its bound, none when it
    has no bound."""
    bounds: dict[str, tuple[str, ...]] = {}
    for each in node.type_params:
        if isinstance(each, ast.TypeVar | ast.ParamSpec | ast.TypeVarTuple):
            bounds[each.name] = _names(each.bound) if isinstance(each, ast.TypeVar) else ()
    return tuple(dict.fromkeys(name for each in wanted for name in bounds.get(each, (each,))))


def signature_of(node: ast.FunctionDef | ast.AsyncFunctionDef) -> Signature:
    """The signature of a function, public or private: the names of its annotated parameters and
    of its return."""
    arguments = (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
    taken = tuple(name for each in arguments for name in _names(each.annotation))
    return Signature(
        node.name, node.lineno, _bound(node, taken), _bound(node, _names(node.returns))
    )


def signatures_of(source: str) -> Read:
    """The aliases and the public functions at the top level of the source, in its order."""
    body = tree_of(source).body
    aliases = tuple(made for made in map(_alias, body) if made is not None)
    functions = tuple(
        signature_of(node)
        for node in body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and not node.name.startswith("_")
    )
    return Read(aliases, functions)
