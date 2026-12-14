"""The criterion of S-0299: a Spike's description holds a line falsified by: and a line budget:.

fgraph add spike refuses, exit 2 and nothing added, a description that lacks either line or has
none, and adds a Spike whose description holds both. Run end to end on a record in a temporary
directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

HYPOTHESIS = ("--hypothesis", "if the parser reads both lines, then no Spike lacks one")
FALSIFIED = "falsified by: a Spike the parser adds with neither line"
BUDGET = "budget: one run of the suite"
SPIKE_FILE = Path(".fgraph") / "items" / "Q-0001.toml"


def add_spike(*description: str) -> list[str]:
    """The command that adds a Spike with the description lines given, if any."""
    if not description:
        return ["add", "spike", "a spike title", *HYPOTHESIS]
    return ["add", "spike", "a spike title", *HYPOTHESIS, "--description", "\n".join(description)]


class TestASpikeDescriptionWithoutFalsifiedBy:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(add_spike("Compare two parsers.", BUDGET), tmp_path)

    @pytest.mark.xfail(strict=True, reason="T-1716 refuses it")
    def test_add_is_refused_with_exit_two(self, added: Outcome) -> None:
        assert added.status == 2

    @pytest.mark.xfail(strict=True, reason="T-1716 names the line")
    def test_refusal_names_the_falsified_by_line(self, added: Outcome) -> None:
        assert "falsified by:" in added.err

    @pytest.mark.xfail(strict=True, reason="T-1716 adds nothing")
    def test_nothing_is_added(self, added: Outcome, tmp_path: Path) -> None:
        assert not (tmp_path / SPIKE_FILE).exists()


class TestASpikeDescriptionWithoutBudget:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(add_spike("Compare two parsers.", FALSIFIED), tmp_path)

    @pytest.mark.xfail(strict=True, reason="T-1716 refuses it")
    def test_add_is_refused_with_exit_two(self, added: Outcome) -> None:
        assert added.status == 2

    @pytest.mark.xfail(strict=True, reason="T-1716 names the line")
    def test_refusal_names_the_budget_line(self, added: Outcome) -> None:
        assert "budget:" in added.err

    @pytest.mark.xfail(strict=True, reason="T-1716 adds nothing")
    def test_nothing_is_added(self, added: Outcome, tmp_path: Path) -> None:
        assert not (tmp_path / SPIKE_FILE).exists()


class TestASpikeDescriptionWithNeitherLine:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(add_spike("Compare two parsers."), tmp_path)

    @pytest.mark.xfail(strict=True, reason="T-1716 refuses it")
    def test_add_is_refused_with_exit_two(self, added: Outcome) -> None:
        assert added.status == 2

    @pytest.mark.xfail(strict=True, reason="T-1716 names the falsified by: line")
    def test_refusal_names_the_falsified_by_line(self, added: Outcome) -> None:
        assert "falsified by:" in added.err


class TestASpikeAddedWithNoDescription:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(add_spike(), tmp_path)

    @pytest.mark.xfail(strict=True, reason="T-1716 refuses it")
    def test_add_is_refused_with_exit_two(self, added: Outcome) -> None:
        assert added.status == 2


class TestASpikeDescriptionWithBothLines:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(add_spike("Compare two parsers.", FALSIFIED, BUDGET), tmp_path)

    def test_add_names_the_spike_by_its_q_id(self, added: Outcome) -> None:
        assert added.out == "added Q-0001\n"
