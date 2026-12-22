"""The tool about of fgraph mcp with domains true: the command it runs, and its listing."""

import json
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.mcp.reads import ABOUT
from flowgraph.mcp.tools import Command, command_of
from tests.functional.command import Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def served(tmp_path: Path) -> tuple[Session, Path, FakeGit]:
    """A session on a record with the term order and a package billing that holds its home."""
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    source = checkout / "src" / "billing"
    source.mkdir(parents=True)
    (source / "order.py").write_text("class Order:\n    total: int\n", encoding="utf-8")
    assert fgraph_on_fake(["add", "term", "order", "--means", "a sale"], checkout, repo).status == 0
    return Session(checkout, open_git=repo.open_git, load_config=read_config), checkout, repo


def test_about_with_domains_ends_its_command_in_the_option() -> None:
    command = command_of(ABOUT, {"directory": str(DIRECTORY), "id": "order", "domains": True})
    assert command == Command(DIRECTORY, ["about", "order", "--format", "json", "--domains"])


def test_about_without_domains_builds_the_command_as_before() -> None:
    command = command_of(ABOUT, {"directory": str(DIRECTORY), "id": "order"})
    assert command == Command(DIRECTORY, ["about", "order", "--format", "json"])


def test_the_schema_of_about_lists_domains_as_optional() -> None:
    schema = ABOUT.arguments.model_json_schema()
    assert "domains" in schema["properties"]
    assert "domains" not in schema.get("required", [])


def test_the_argument_domains_says_it_answers_the_homes_of_a_term_in_each_domain() -> None:
    schema = ABOUT.arguments.model_json_schema()
    text = schema["properties"]["domains"]["description"]
    assert ("of a term" in text, "homes" in text, "domain" in text) == (True, True, True)


def test_the_tool_with_domains_true_answers_the_listing_of_the_command(tmp_path: Path) -> None:
    session, checkout, repo = served(tmp_path)
    arguments = {"directory": str(checkout), "id": "order", "domains": True}
    result = session.request("tools/call", {"name": "about", "arguments": arguments})["result"]
    command = fgraph_on_fake(["about", "order", "--domains", "--format", "json"], checkout, repo)
    assert result["content"][0]["text"] == command.out


def test_the_tool_with_domains_true_of_a_term_with_no_home_answers_one_listing(
    tmp_path: Path,
) -> None:
    session, checkout, repo = served(tmp_path)
    assert (
        fgraph_on_fake(["add", "term", "invoice", "--means", "a bill"], checkout, repo).status == 0
    )
    arguments = {"directory": str(checkout), "id": "invoice", "domains": True}
    result = session.request("tools/call", {"name": "about", "arguments": arguments})["result"]
    command = fgraph_on_fake(["about", "invoice", "--domains", "--format", "json"], checkout, repo)
    assert (result.get("isError", False), result["content"][0]["text"]) == (False, command.out)


def test_the_tool_with_domains_true_of_an_id_that_is_no_term_is_an_error(tmp_path: Path) -> None:
    session, checkout, _ = served(tmp_path)
    arguments = {"directory": str(checkout), "id": "S-0001", "domains": True}
    result = session.request("tools/call", {"name": "about", "arguments": arguments})["result"]
    assert result["isError"] is True


def test_the_tool_with_through_and_domains_true_is_an_error(tmp_path: Path) -> None:
    session, checkout, _ = served(tmp_path)
    arguments = {"directory": str(checkout), "id": "order", "through": True, "domains": True}
    result = session.request("tools/call", {"name": "about", "arguments": arguments})["result"]
    assert result["isError"] is True


def test_about_with_an_empty_id_and_domains_ends_its_command_in_the_option() -> None:
    command = command_of(ABOUT, {"directory": str(DIRECTORY), "id": [], "domains": True})
    assert command == Command(DIRECTORY, ["about", "--format", "json", "--domains"])


def test_the_argument_domains_says_an_empty_id_answers_the_shapes_two_domains_hold() -> None:
    text = ABOUT.arguments.model_json_schema()["properties"]["domains"]["description"]
    assert "with id []" in text and "shapes" in text


def test_the_tool_with_an_empty_id_and_domains_true_answers_the_shapes_of_the_command(
    tmp_path: Path,
) -> None:
    session, checkout, repo = served(tmp_path)
    for path, name in (("src/billing/receipt.py", "Receipt"), ("src/shipping/slip.py", "Slip")):
        target = checkout / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"class {name}:\n    id: int\n    total: int\n", encoding="utf-8")
    arguments = {"directory": str(checkout), "id": [], "domains": True}
    result = session.request("tools/call", {"name": "about", "arguments": arguments})["result"]
    command = fgraph_on_fake(["about", "--domains", "--format", "json"], checkout, repo)
    assert (result.get("isError", False), result["content"][0]["text"]) == (False, command.out)
    assert json.loads(command.out)["count"] == 1
