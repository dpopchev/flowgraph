"""The criterion of S-0306: fgraph amend refuses a Spike's description that lacks its lines.

fgraph amend of a Spike with --description refuses, exit 2 and nothing written, a text that lacks
falsified by: or budget: or is blank, with the line fgraph add spike gives for that lack; a text
holding both lines is written and named as amended. Run in process on a record in a temporary
directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_SPIKE = [
    "add",
    "spike",
    "a spike title",
    "--hypothesis",
    "if the parser reads both lines, then no Spike lacks one",
    "--description",
    "Compare two parsers.\nfalsified by: a Spike the parser adds with neither line\n"
    "budget: one run of the suite",
]
SHOW = ["show", "Q-0001"]
BOTH_LINES = (
    "Compare the two parsers again.\nfalsified by: a Spike amended with a line lacking\n"
    "budget: one run of the suite"
)
BUDGET_REFUSAL = (
    "fgraph: error: a Spike's --description has no budget: line; give each on its own line, as "
    "budget: the time or the runs the test takes"
)
FALSIFIED_REFUSAL = (
    "fgraph: error: a Spike's --description has no falsified by: line; give each on its own line, "
    "as falsified by: what would show the hypothesis wrong"
)
BOTH_REFUSAL = (
    "fgraph: error: a Spike's --description has no falsified by: line and no budget: line; give "
    "each on its own line, as falsified by: what would show the hypothesis wrong / budget: the "
    "time or the runs the test takes"
)
REFUSED = (
    pytest.param("Compare two parsers.\nfalsified by: a Spike", BUDGET_REFUSAL, id="no-budget"),
    pytest.param("Compare two parsers.\nbudget: one run", FALSIFIED_REFUSAL, id="no-falsified"),
    pytest.param("Compare two parsers.", BOTH_REFUSAL, id="neither"),
    pytest.param("", BOTH_REFUSAL, id="blank"),
)


def amend_of(description: str) -> list[str]:
    """The command that amends Q-0001 with the description given."""
    return ["amend", "Q-0001", "--description", description]


@pytest.fixture
def spike(tmp_path: Path) -> str:
    """The show of Q-0001, a Spike added with both lines, before any amend."""
    fgraph(ADD_SPIKE, tmp_path)
    return fgraph(SHOW, tmp_path).out


class TestAmendOfASpikeWithoutItsLines:
    @pytest.mark.parametrize(("description", "refusal"), REFUSED)
    def test_is_refused_with_exit_two(
        self, tmp_path: Path, spike: str, description: str, refusal: str
    ) -> None:
        assert fgraph(amend_of(description), tmp_path).status == 2

    @pytest.mark.parametrize(("description", "refusal"), REFUSED)
    def test_last_line_is_the_refusal_of_add(
        self, tmp_path: Path, spike: str, description: str, refusal: str
    ) -> None:
        last = fgraph(amend_of(description), tmp_path).err.splitlines()[-1]
        assert last == refusal

    @pytest.mark.parametrize(("description", "refusal"), REFUSED)
    def test_nothing_is_written(
        self, tmp_path: Path, spike: str, description: str, refusal: str
    ) -> None:
        fgraph(amend_of(description), tmp_path)
        assert fgraph(SHOW, tmp_path).out == spike


class TestAmendOfAStartedSpikeWithoutItsLines:
    @pytest.fixture
    def amended(self, tmp_path: Path, spike: str) -> Outcome:
        fgraph(["start", "Q-0001"], tmp_path)
        return fgraph(
            [*amend_of("Compare two parsers."), "--deviation", "a changed question"], tmp_path
        )

    def test_is_refused_with_exit_two(self, amended: Outcome) -> None:
        assert amended.status == 2

    def test_last_line_is_the_refusal_of_add(self, amended: Outcome) -> None:
        assert amended.err.splitlines()[-1] == BOTH_REFUSAL


class TestAmendOfASpikeWithBothLines:
    @pytest.fixture
    def amended(self, tmp_path: Path, spike: str) -> Outcome:
        return fgraph(amend_of(BOTH_LINES), tmp_path)

    def test_exits_with_zero(self, amended: Outcome) -> None:
        assert amended.status == 0

    def test_names_the_spike_as_amended(self, amended: Outcome) -> None:
        assert amended.out == "amended Q-0001\n"

    def test_shows_the_new_description(self, amended: Outcome, tmp_path: Path) -> None:
        assert "  description  Compare the two parsers again." in fgraph(SHOW, tmp_path).out
