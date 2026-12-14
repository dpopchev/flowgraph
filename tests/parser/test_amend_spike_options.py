"""The options --option and --measure of amend: a Spike of yes or no is stated as options.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

DESCRIPTION = ["--description", "falsified by: x\nbudget: one run"]
ADD_SPIKE = ["add", "spike", "a spike", "--hypothesis", "Can it?", *DESCRIPTION]
ADD_OPTIONS = [
    "add",
    "spike",
    "a spike",
    "--option",
    "A",
    "--option",
    "B",
    "--measure",
    "M",
    *DESCRIPTION,
]
ADD_STORY = ["add", "story", "a title", "--given", "g", "--when", "w", "--then", "t"]
AMEND = ["amend", "Q-0001", "--option", "A", "--option", "B", "--measure", "M"]


def test_an_amend_to_options_prints_them_as_an_add_with_options_does(tmp_path: Path) -> None:
    amended = tmp_path / "amended"
    added = tmp_path / "added"
    amended.mkdir()
    added.mkdir()
    runs(amended, ADD_SPIKE, AMEND)
    runs(added, ADD_OPTIONS)
    assert fgraph(["show", "Q-0001"], amended).out == fgraph(["show", "Q-0001"], added).out


def test_an_amend_to_options_exits_with_zero(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_SPIKE, AMEND).status == 0


def test_a_measure_alone_replaces_the_measures_of_a_spike_of_options(tmp_path: Path) -> None:
    runs(tmp_path, ADD_OPTIONS, ["amend", "Q-0001", "--measure", "N"])
    assert "  measure 1    N" in fgraph(["show", "Q-0001"], tmp_path).out


@pytest.mark.parametrize(
    ("argvs", "error"),
    [
        (
            [ADD_SPIKE, ["amend", "Q-0001", "--option", "A", "--option", "B"]],
            "a comparison takes 1 measure or more, not 0",
        ),
        (
            [ADD_SPIKE, [*AMEND, "--hypothesis", "Can it?"]],
            "--hypothesis is amended alone: not with --option or --measure",
        ),
        (
            [ADD_SPIKE, ["amend", "Q-0001", "--measure", "M"]],
            "--measure goes with --option, not --hypothesis",
        ),
        (
            [ADD_STORY, ["amend", "S-0001", "--option", "A"]],
            "S-0001 has no hypothesis, options or measures: it states a Given / When / Then",
        ),
        (
            [ADD_STORY, ["amend", "S-0001", "--hypothesis", "Can it?"]],
            "S-0001 has no hypothesis, options or measures: it states a Given / When / Then",
        ),
    ],
    ids=["no-measure", "hypothesis-beside", "measure-alone", "option-on-story", "hyp-on-story"],
)
def test_a_refused_amend_exits_with_two_and_names_why(
    argvs: list[list[str]], error: str, tmp_path: Path
) -> None:
    outcome = runs(tmp_path, *argvs)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [f"fgraph: error: {error}"])


def test_an_option_beside_means_is_refused(tmp_path: Path) -> None:
    runs(tmp_path, ["add", "term", "word", "--means", "a word"])
    outcome = fgraph(["amend", "word", "--means", "x", "--option", "A"], tmp_path)
    assert (outcome.status, "--option" in outcome.err) == (2, True)
