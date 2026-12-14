"""A Spike added as options compared on measures; a malformed one exits 2 and adds nothing."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

BASE = ["add", "spike", "T", "--description", "falsified by: x\nbudget: one run"]


def test_the_add_of_options_on_a_measure_prints_the_id(tmp_path: Path) -> None:
    added = fgraph([*BASE, "--option", "A", "--option", "B", "--measure", "M"], tmp_path)
    assert (added.status, added.out) == (0, "added Q-0001\n")


@pytest.mark.parametrize(
    ("given", "refusal"),
    [
        (["--option", "A", "--measure", "M"], "a comparison takes 2 options or more, not 1"),
        (["--option", "A", "--option", "B"], "a comparison takes 1 measure or more, not 0"),
        (["--option", "A", "--option", "A", "--measure", "M"], "option 2 repeats option 1: 'A'"),
        (
            ["--hypothesis", "is it so?", "--option", "A"],
            "argument --option: not allowed with argument --hypothesis",
        ),
        (
            ["--hypothesis", "is it so?", "--measure", "M"],
            "--measure goes with --option, not --hypothesis",
        ),
    ],
    ids=["one-option", "no-measure", "option-twice", "option-and-hypothesis", "measure-alone"],
)
def test_a_malformed_spike_exits_2_and_adds_nothing(
    tmp_path: Path, given: list[str], refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    refused = fgraph([*BASE, *given], tmp_path)
    printed = refused.err + capsys.readouterr().err
    assert (
        refused.status,
        printed.splitlines()[-1].split(": error: ")[-1],
        list(tmp_path.rglob("Q-*.toml")),
    ) == (2, refusal, [])


def test_the_help_of_add_says_a_spike_compares_options(tmp_path: Path) -> None:
    help_text = " ".join(fgraph(["add", "--help"], tmp_path).out.split())
    assert "spike a question to answer, with its hypothesis or the options it compares" in help_text
