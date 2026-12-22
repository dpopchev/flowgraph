"""The calls of the public functions of a Python module, read from its text (S-0393).

A call is of a name, as `started(order)`, or of an attribute of a name, as
`shipping.started(order)`; a call of anything deeper, a method of a value or a chain, is not read.
A call that stands alone as a statement throws its value away and is not read: a check that only
refuses runs no move; nor is a call that is itself an operand of a comparison, whose value is only
tested, as the read-back of a write or `made(x) is not None` (S-0394). Pure: the source is given as
text, and a source that is not valid Python raises SyntaxError.
"""

import ast
from dataclasses import dataclass

from flowgraph.about.signatures import Signature, signatures_of


@dataclass(frozen=True)
class Caller:
    """A function of the top level, public or private: its signature (a private one has no types
    read), the names it calls and the attributes of names it calls, as pairs of the name and the
    attribute, nested functions included."""

    signature: Signature
    names: frozenset[str]
    attributes: frozenset[tuple[str, str]]
    public: bool = True


def _discarded(node: ast.AST) -> set[int]:
    """The ids of the calls under the node that stand alone as a statement, awaited or not, and of
    those that are an operand of a comparison."""
    found: set[int] = set()
    for each in ast.walk(node):
        if isinstance(each, ast.Expr):
            value = each.value.value if isinstance(each.value, ast.Await) else each.value
            if isinstance(value, ast.Call):
                found.add(id(value))
        if isinstance(each, ast.Compare):
            found.update(
                id(one) for one in (each.left, *each.comparators) if isinstance(one, ast.Call)
            )
    return found


def _called(node: ast.AST) -> tuple[set[str], set[tuple[str, str]]]:
    """The names called and the attributes of names called anywhere under the node, the calls
    whose value is thrown away left out."""
    names: set[str] = set()
    attributes: set[tuple[str, str]] = set()
    discarded = _discarded(node)
    for each in ast.walk(node):
        if not isinstance(each, ast.Call) or id(each) in discarded:
            continue
        if isinstance(each.func, ast.Name):
            names.add(each.func.id)
        elif isinstance(each.func, ast.Attribute) and isinstance(each.func.value, ast.Name):
            attributes.add((each.func.value.id, each.func.attr))
    return names, attributes


def callers_of(source: str) -> tuple[Caller, ...]:
    """The functions at the top level of the source with what each calls, in its order: the public
    ones with their types, the private ones as walked through on the way to a command."""
    tree = ast.parse(source)
    signatures = {made.name: made for made in signatures_of(source).functions}
    found: list[Caller] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            names, attributes = _called(node)
            made = signatures.get(node.name) or Signature(node.name, node.lineno, (), ())
            found.append(
                Caller(made, frozenset(names), frozenset(attributes), node.name in signatures)
            )
    return tuple(found)
