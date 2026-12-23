"""The calls of the public functions of a Python module, read from its text (S-0393).

A call is of a name, as `started(order)`, or of an attribute of a name, as
`shipping.started(order)`; a call of anything deeper, a method of a value or a chain, is not read.
A call that stands alone as a statement throws its value away: it is kept apart, as thrown, for a
helper that acts by its effects is called so (B-0253), and a check that only refuses runs no move.
A call that is itself an operand of a comparison, whose value is only tested, as the read-back of a
write or `made(x) is not None`, is not read (S-0394). Pure: the source is given as text, and a
source that is not valid Python raises SyntaxError.
"""

import ast
from dataclasses import dataclass

from flowgraph.about.signatures import Signature, signature_of, signatures_of
from flowgraph.about.source import tree_of


@dataclass(frozen=True)
class Caller:
    """A function of the top level, public or private: its signature, the types of a private one
    read too, the names it calls and the attributes of names it calls, as pairs of the name and the
    attribute, nested functions included; the calls that stand alone as a statement are kept apart
    in thrown and thrown_attributes."""

    signature: Signature
    names: frozenset[str]
    attributes: frozenset[tuple[str, str]]
    public: bool = True
    thrown: frozenset[str] = frozenset()
    thrown_attributes: frozenset[tuple[str, str]] = frozenset()


def _statements(node: ast.AST) -> set[int]:
    """The ids of the calls under the node that stand alone as a statement, awaited or not."""
    found: set[int] = set()
    for each in ast.walk(node):
        if isinstance(each, ast.Expr):
            value = each.value.value if isinstance(each.value, ast.Await) else each.value
            if isinstance(value, ast.Call):
                found.add(id(value))
    return found


def _compared(node: ast.AST) -> set[int]:
    """The ids of the calls under the node that are an operand of a comparison."""
    return {
        id(one)
        for each in ast.walk(node)
        if isinstance(each, ast.Compare)
        for one in (each.left, *each.comparators)
        if isinstance(one, ast.Call)
    }


type Names = tuple[set[str], set[tuple[str, str]]]


def _called(node: ast.AST) -> tuple[Names, Names]:
    """The names called and the attributes of names called anywhere under the node: the calls whose
    value is used, then those that stand as a statement; a call only compared is in neither."""
    used: Names = (set(), set())
    thrown: Names = (set(), set())
    statements, compared = _statements(node), _compared(node)
    for each in ast.walk(node):
        if not isinstance(each, ast.Call) or id(each) in compared:
            continue
        names, attributes = thrown if id(each) in statements else used
        if isinstance(each.func, ast.Name):
            names.add(each.func.id)
        elif isinstance(each.func, ast.Attribute) and isinstance(each.func.value, ast.Name):
            attributes.add((each.func.value.id, each.func.attr))
    return used, thrown


def callers_of(source: str) -> tuple[Caller, ...]:
    """The functions at the top level of the source with what each calls, in its order: the public
    ones with their types, the private ones as walked through on the way to a command."""
    tree = tree_of(source)
    signatures = {made.name: made for made in signatures_of(source).functions}
    found: list[Caller] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            (names, attributes), (thrown, thrown_attributes) = _called(node)
            found.append(
                Caller(
                    signatures.get(node.name) or signature_of(node),
                    frozenset(names),
                    frozenset(attributes),
                    node.name in signatures,
                    frozenset(thrown),
                    frozenset(thrown_attributes),
                )
            )
    return tuple(found)
