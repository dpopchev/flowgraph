"""Each step of the port says what it answers and when it refuses, as the docstring of its field.

The fields of WorkTree, LandingSteps and ReleaseSteps are read with dataclasses.fields; the
string literal after each is read with ast. This proves no step lacks its entry and that the
entry names the arguments the step takes; the adapter tests prove the text is right.
"""

import ast
import collections.abc
import dataclasses
import inspect
import re
import typing
from pathlib import Path

import pytest

from flowgraph.development import steps, work_tree

pytestmark = pytest.mark.command

ENTRY = re.compile(r"^(?P<name>\w+)\((?P<arguments>[^)]*)\) -> \S")


def docstrings(module: object, class_name: str) -> dict[str, str]:
    """The string literal after each annotated field of the class, by field name."""
    tree = ast.parse(Path(inspect.getfile(module)).read_text())  # type: ignore[arg-type]
    (found,) = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and node.name == class_name
    ]
    texts: dict[str, str] = {}
    for before, after in zip(found.body, found.body[1:], strict=False):
        if (
            isinstance(before, ast.AnnAssign)
            and isinstance(before.target, ast.Name)
            and isinstance(after, ast.Expr)
            and isinstance(after.value, ast.Constant)
            and isinstance(after.value.value, str)
        ):
            texts[before.target.id] = after.value.value
    return texts


def steps_of(cls: type) -> list[tuple[str, int]]:
    """The name and the argument count of each field of the class that is a Callable."""
    named = typing.get_type_hints(cls)
    found: list[tuple[str, int]] = []
    for field in dataclasses.fields(cls):
        hint = named[field.name]
        if typing.get_origin(hint) is collections.abc.Callable:
            found.append((field.name, len(typing.get_args(hint)[0])))
    return found


CASES = [
    (cls, module, name, count)
    for cls, module in [
        (work_tree.WorkTree, work_tree),
        (steps.LandingSteps, steps),
        (steps.ReleaseSteps, steps),
    ]
    for name, count in steps_of(cls)
]


@pytest.mark.parametrize(
    ("cls", "module", "name", "count"),
    CASES,
    ids=[f"{cls.__name__}.{name}" for cls, _, name, _ in CASES],
)
def test_a_step_says_what_it_answers_with_as_many_arguments_as_it_takes(
    cls: type, module: object, name: str, count: int
) -> None:
    text = docstrings(module, cls.__name__).get(name, "")
    entry = ENTRY.match(text)

    assert (
        entry is not None
        and entry["name"] == name
        and len([a for a in entry["arguments"].split(",") if a.strip()]) == count
    ), f"{cls.__name__}.{name}: the docstring after the field is {text!r}"
