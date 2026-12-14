"""The types a Python source defines, with their bases and fields, read with ast (S-0294).

Pure: the source is given as text and nothing is read from the disk.
"""

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelField:
    """A field of a type: an annotated name of its class body and the text of its annotation."""

    name: str
    annotation: str


@dataclass(frozen=True)
class ModelType:
    """A class defined at the top level of a module, with its positional bases and its fields."""

    name: str
    bases: tuple[str, ...]
    fields: tuple[ModelField, ...]


def _field(node: ast.stmt) -> ModelField | None:
    """The field an annotated name of a class body declares; None for any other statement."""
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return ModelField(node.target.id, ast.unparse(node.annotation))
    return None


def _type(node: ast.ClassDef) -> ModelType:
    """The type a class definition declares; keywords of its line are left out."""
    fields = tuple(made for made in map(_field, node.body) if made is not None)
    return ModelType(node.name, tuple(ast.unparse(base) for base in node.bases), fields)


def types_of(source: str) -> list[ModelType]:
    """The types defined at the top level of the source, in its order.

    A source that is not valid Python raises SyntaxError, left to the caller.
    """
    return [_type(node) for node in ast.parse(source).body if isinstance(node, ast.ClassDef)]
