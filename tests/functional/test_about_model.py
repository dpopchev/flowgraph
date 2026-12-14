"""The criterion of S-0294: fgraph about of a term lists the types of the module named after it.

Run end to end on a record in a temporary directory, through the file adapters of the package;
the tool about of fgraph mcp is served in process on the same record.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, Session, fgraph, files_of

pytestmark = [
    pytest.mark.functional,
    pytest.mark.xfail(strict=True, reason="S-0294: the model of a term is not read yet"),
]

ORDER = ["add", "term", "order", "--means", "a request to buy"]
WIDGET = ["add", "term", "widget", "--means", "a part that holds"]
SOURCE = (
    "class Entity:\n    pass\n\n\nclass Order(Entity):\n    total: int\n    lines: list[Line]\n"
)
MODULE = "src/shop/order.py"
BROKEN = "src/other/order.py"
TEXT = f"  model (2)\n    Entity  {MODULE}\n    Order(Entity)  {MODULE}\n      total: int\n"
TYPES = [
    {"name": "Entity", "bases": [], "fields": []},
    {
        "name": "Order",
        "bases": ["Entity"],
        "fields": [
            {"name": "total", "annotation": "int"},
            {"name": "lines", "annotation": "list[Line]"},
        ],
    },
]


def write(root: Path, path: str, text: str) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A record that holds the terms order and widget, and the module src/shop/order.py."""
    fgraph(ORDER, tmp_path)
    fgraph(WIDGET, tmp_path)
    write(tmp_path, MODULE, SOURCE)
    return tmp_path


def model_of(about: Outcome) -> list[dict[str, Any]]:
    """The key model of the JSON the command printed."""
    return json.loads(about.out)["model"]


def test_the_text_lists_each_type_with_its_bases_and_its_fields(project: Path) -> None:
    about = fgraph(["about", "order"], project)
    assert (about.status, TEXT in about.out, "      lines: list[Line]\n" in about.out) == (
        0,
        True,
        True,
    )


def test_the_json_lists_each_type_with_its_bases_and_its_fields(project: Path) -> None:
    about = fgraph(["about", "order", "--format", "json"], project)
    assert (about.status, model_of(about)) == (0, [{"path": MODULE, "types": TYPES}])


def test_the_tool_about_answers_the_json_of_the_command(project: Path) -> None:
    command = fgraph(["about", "order", "--format", "json"], project)
    reply = Session(project).call("about", directory=str(project), id="order")
    answered = json.loads(reply["result"]["content"][0]["text"])
    assert (answered, answered["model"][0]["path"]) == (json.loads(command.out), MODULE)


def test_a_term_no_module_is_named_after_lists_no_type_in_the_text(project: Path) -> None:
    about = fgraph(["about", "widget"], project)
    listed = fgraph(["about", "order"], project)
    assert (about.status, "model" in about.out, TEXT in listed.out) == (0, False, True)


def test_a_term_no_module_is_named_after_lists_no_type_in_the_json(project: Path) -> None:
    about = fgraph(["about", "widget", "--format", "json"], project)
    assert (about.status, model_of(about)) == (0, [])


def test_a_module_that_is_not_valid_python_is_named_on_the_error_stream(project: Path) -> None:
    write(project, BROKEN, "class (:\n")
    about = fgraph(["about", "order"], project)
    assert (about.status, BROKEN in about.err, TEXT in about.out) == (0, True, True)


def test_the_read_writes_nothing(project: Path) -> None:
    before = files_of(project)
    about = fgraph(["about", "order"], project)
    assert (files_of(project) == before, TEXT in about.out) == (True, True)
