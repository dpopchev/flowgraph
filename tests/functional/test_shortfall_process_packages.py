"""The criterion of B-0184: fgraph shortfall lists no package named after a term of the process
or of the developer's own process terms as package-no-term.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


def package_at(cwd: Path, name: str) -> None:
    """Make the package src/app/NAME, an empty module of the app folder."""
    folder = cwd / "src" / "app" / name
    folder.mkdir(parents=True)
    (folder / "__init__.py").write_text("", encoding="utf-8")


def packages_listed(cwd: Path) -> list[object]:
    """The subjects of package-no-term in the JSON of shortfall."""
    out = json.loads(fgraph(["shortfall", "--format", "json"], cwd).out)
    found = next(each["found"] for each in out["kinds"] if each["kind"] == "package-no-term")
    return [each["subject"] for each in found]


@pytest.mark.xfail(strict=True, reason="B-0184: the process terms are not given to the kind")
def test_a_package_named_after_a_term_of_the_process_is_not_listed(tmp_path: Path) -> None:
    fgraph(["add", "term", "story", "--means", "a unit of new behavior"], tmp_path)
    package_at(tmp_path, "story")
    assert "story" not in packages_listed(tmp_path)


@pytest.mark.xfail(strict=True, reason="B-0184: the process terms are not given to the kind")
def test_a_package_named_after_a_term_put_on_the_process_is_not_listed(tmp_path: Path) -> None:
    fgraph(["add", "term", "gadget", "--means", "a small device"], tmp_path)
    fgraph(["amend", "gadget", "--side", "process"], tmp_path)
    package_at(tmp_path, "gadget")
    assert "gadget" not in packages_listed(tmp_path)


def test_a_package_named_after_a_term_of_the_project_is_not_listed(tmp_path: Path) -> None:
    fgraph(["add", "term", "widget", "--means", "a small part"], tmp_path)
    package_at(tmp_path, "widget")
    assert "widget" not in packages_listed(tmp_path)
