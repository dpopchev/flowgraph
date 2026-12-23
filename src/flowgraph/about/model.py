"""The types a Python source defines, with their bases, fields and members (S-0294, S-0298).

Pure: the source is given as text and nothing is read from the disk.
"""

import ast
from collections.abc import Collection
from dataclasses import dataclass

from flowgraph.about.source import tree_of

ENUM_BASES = frozenset({"Enum", "StrEnum", "IntEnum", "Flag", "IntFlag"})


@dataclass(frozen=True)
class ModelField:
    """A field of a type: an annotated name of its class body and the text of its annotation."""

    name: str
    annotation: str


@dataclass(frozen=True)
class ModelMember:
    """A member of an Enum: its name and the text of its literal value, None for no literal."""

    name: str
    value: str | None


@dataclass(frozen=True)
class ModelType:
    """A class defined at the top level of a module, with its bases, fields and members."""

    name: str
    bases: tuple[str, ...]
    fields: tuple[ModelField, ...]
    members: tuple[ModelMember, ...] = ()


def _field(node: ast.stmt) -> ModelField | None:
    """The field an annotated name of a class body declares; None for any other statement."""
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return ModelField(node.target.id, ast.unparse(node.annotation))
    return None


def _member(node: ast.stmt) -> ModelMember | None:
    """The member a single-name assignment of an Enum body declares; None for any other one."""
    if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
        return None
    target = node.targets[0]
    if not isinstance(target, ast.Name) or target.id.startswith("_"):
        return None
    value = ast.unparse(node.value) if isinstance(node.value, ast.Constant) else None
    return ModelMember(target.id, value)


def _is_enum(base: ast.expr, enum_names: Collection[str]) -> bool:
    """Whether a base names an Enum: a name of the enum module or a local Enum, or enum.X."""
    if isinstance(base, ast.Name):
        return base.id in enum_names
    return (
        isinstance(base, ast.Attribute)
        and isinstance(base.value, ast.Name)
        and base.value.id == "enum"
        and base.attr in ENUM_BASES
    )


def _enum_names(tree: ast.Module) -> set[str]:
    """The names an Enum base may be written as in the module: the bare and the imported ones."""
    names = set(ENUM_BASES)
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "enum":
            names.update(alias.asname or alias.name for alias in node.names)
    return names


def _type(node: ast.ClassDef, is_enum: bool) -> ModelType:
    """The type a class definition declares: keywords left out, members kept for an Enum."""
    fields = tuple(made for made in map(_field, node.body) if made is not None)
    bases = tuple(ast.unparse(base) for base in node.bases)
    if not is_enum:
        return ModelType(node.name, bases, fields)
    members = tuple(made for made in map(_member, node.body) if made is not None)
    return ModelType(node.name, bases, fields, members)


def types_of(source: str) -> list[ModelType]:
    """The types defined at the top level of the source, in its order.

    A class with a base that is an Enum is an Enum, and so is a subclass of an Enum above it.
    A source that is not valid Python raises SyntaxError, left to the caller.
    """
    tree = tree_of(source)
    enum_names = _enum_names(tree)
    types: list[ModelType] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            is_enum = any(_is_enum(base, enum_names) for base in node.bases)
            types.append(_type(node, is_enum))
            if is_enum:
                enum_names.add(node.name)
    return types
