"""The arguments of complete and land: `--answer` takes a word, beside `--decision`."""

import pytest

from flowgraph.parser import build_command_line

pytestmark = pytest.mark.view

COMMAND_LINE = build_command_line()


@pytest.mark.parametrize("command", ["complete", "land"])
@pytest.mark.parametrize(
    ("answer", "kept"), [([], None), (["--answer", "no"], "no"), (["--answer", "yes"], "yes")]
)
def test_the_command_takes_the_answer_given_or_none(
    command: str, answer: list[str], kept: str | None
) -> None:
    assert COMMAND_LINE.parser.parse_args([command, "Q-0001", *answer]).answer == kept


@pytest.mark.parametrize("command", ["complete", "land"])
def test_the_command_keeps_an_answer_other_than_yes_or_no_for_the_spike_to_refuse(
    command: str,
) -> None:
    args = COMMAND_LINE.parser.parse_args([command, "Q-0001", "--answer", "maybe"])
    assert args.answer == "maybe"
