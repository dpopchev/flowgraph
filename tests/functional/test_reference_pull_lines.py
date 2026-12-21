"""docs/reference.md quotes the lines the code prints that it only described (S-0374).

The two lines of argparse are produced by the command, run in process with no tracker opened, and
read from the error output; the plan line of two Stories and the refusal of a Feature start are
those the tests that assert them hold. Each must stand in the page as a line of a block.
"""

from pathlib import Path

import pytest

from tests.development.overlap.test_feature_files_free import LINE as FEATURE_START
from tests.functional.command import fgraph
from tests.functional.test_release_plural_kinds import PLAN

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
TWO_WORDS = "fgraph tracker pull: error: argument --take: not allowed with argument --keep"
ASK = (
    "fgraph tracker pull: error: argument --resolution: invalid choice: 'ask'"
    " (choose from 'record', 'tracker')"
)
TWO_STORIES = f"(minor: S-0001, S-0002 are Stories); {PLAN}"


def quoted() -> list[str]:
    """The lines of the page, each without the mark of a printed line."""
    lines = REFERENCE.read_text(encoding="utf-8").splitlines()
    return [line.removeprefix("# ") for line in lines]


def refused(argv: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    """The status of the command and the last line of its error output."""
    outcome = fgraph(argv, tmp_path)
    return outcome.status, capsys.readouterr().err.splitlines()[-1]


def test_the_refusal_of_keep_with_take_is_the_line_the_command_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, line = refused(["tracker", "pull", "--keep", "--take"], tmp_path, capsys)
    assert (status, line, line in quoted()) == (2, TWO_WORDS, True)


def test_the_refusal_of_resolution_ask_is_the_line_the_command_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, line = refused(["tracker", "pull", "--resolution", "ask"], tmp_path, capsys)
    assert (status, line, line in quoted()) == (2, ASK, True)


def test_the_plan_line_of_two_stories_stands_in_the_page() -> None:
    plans = [line for line in quoted() if line.startswith("next v")]
    assert [line for line in plans if line.endswith(TWO_STORIES)] != []


def test_the_refusal_of_a_feature_start_for_a_name_held_stands_in_the_page() -> None:
    assert f"fgraph: error: {FEATURE_START}" in quoted()
