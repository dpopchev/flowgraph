"""A term a Risk is about: its show lists the Risk, its rename follows into it, its removal waits.

Run end to end through `run` on the files of a record in a temporary directory.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

RISK = ("add", "risk", "It is refused", "--trigger", "t", "--impact", "i", "--about", "lane")


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a term and a Risk about it."""
    runs(tmp_path, ("add", "term", "lane", "--means", "a path of work"), RISK)
    return tmp_path


def test_a_term_lists_the_risk_about_it(held: Path) -> None:
    assert "R-0001" in fgraph(("show", "lane"), held).out


def test_a_term_a_risk_is_about_keeps_the_risk_at_its_rename(held: Path) -> None:
    runs(held, ("amend", "lane", "--name", "path"))
    assert "  about        path\n" in fgraph(("show", "R-0001"), held).out


def test_a_term_a_risk_is_about_is_not_removed(held: Path) -> None:
    refused = fgraph(("remove", "lane", "--reason", "r"), held)
    assert (refused.status, "R-0001" in refused.err.splitlines()[-1]) == (2, True)
