"""The match of a type to a term and the wholes a term is part of.

Pure: the part-of relations and the sources are given, nothing is read. The terms with no module
and the later reader of the types of a module share these names.
"""

import ast
from collections.abc import Mapping, Sequence


def squashed(name: str) -> str:
    """The name compared: lowercase, - and _ removed, one trailing s dropped."""
    return name.lower().replace("-", "").replace("_", "").removesuffix("s")


def matches(type_name: str, term: str) -> bool:
    """Whether a type name and a term name are the same word: OrderLine, order-line, order_lines."""
    return squashed(type_name) == squashed(term)


def wholes_of(term: str, part_of: Mapping[str, Sequence[str]]) -> list[str]:
    """The part-of ancestors of the term, nearest first, each once, to any depth; is-a is not read.

    A cycle ends where it comes back, and the term itself is never one of its wholes.
    """
    found: list[str] = []
    level = [term]
    while level:
        reached = [whole for each in level for whole in part_of.get(each, ())]
        level = []
        for whole in reached:
            if whole != term and whole not in found:
                found.append(whole)
                level.append(whole)
    return found


def class_names(source: str) -> list[str]:
    """The names of the top-level classes of a Python source; SyntaxError when it is not Python."""
    return [node.name for node in ast.parse(source).body if isinstance(node, ast.ClassDef)]
