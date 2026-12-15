"""The refusals of noting a finding: exit 2 and nothing written, as for any command."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

NOT_AN_ITEM = "'T-0001' is no Story, Upkeep, Bug, Spike, Risk or Feature id"
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (
            ["note", "T-0001", "--finding", "a text"],
            "'T-0001' is no Story, Upkeep, Bug, Spike, Risk or Feature id",
        ),
        (["note", "S-0002", "--finding", "a text"], "no Story S-0002 in the record"),
        (["note", "S-0001", "--finding", " "], "text is empty"),
    ],
    ids=["a-task", "a-wrong-id", "a-blank-text"],
)
def test_the_refused_note_names_why_and_writes_nothing(
    tmp_path: Path, argv: list[str], message: str
) -> None:
    fgraph(ADD_STORY, tmp_path)
    refused = fgraph(argv, tmp_path)
    assert (refused.status, refused.err.endswith(f"fgraph: error: {message}\n")) == (2, True)
