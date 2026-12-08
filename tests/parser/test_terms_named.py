"""The arguments of terms: the names it lists alone, none for every term, and the format."""

import pytest

from flowgraph.parser import build_command_line

pytestmark = pytest.mark.view

PARSER = build_command_line().parser


@pytest.mark.parametrize(
    ("argv", "names"),
    [
        (["terms"], []),
        (["terms", "gate", "task"], ["gate", "task"]),
        (["terms", "--format", "json", "gate"], ["gate"]),
    ],
    ids=["none-by-default", "names-given", "name-after-the-format"],
)
def test_terms_takes_the_names_it_is_given(argv: list[str], names: list[str]) -> None:
    assert PARSER.parse_args(argv).names == names
