"""The criterion of B-0178: the help of land says what a landing through a pull request does.

Run through `run` in a directory that holds no record: the help of a command needs none.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

PHRASES = [
    "no --approved is needed",
    "pushed BRANCH to REMOTE",
    "opened its pull request: URL",
    "ID is not completed: it waits for the merge of its pull request -- run fgraph land ID again once it is merged",
    "exits 0",
    "landed ID at SHA",
]


@pytest.mark.xfail(strict=True, reason="B-0178: the help of land does not yet say it")
def test_the_help_of_land_says_what_a_landing_through_a_pull_request_does() -> None:
    outcome: Outcome = fgraph(["land", "--help"], Path("/work"), record=False, is_dir=lambda _: False)
    joined = " ".join(outcome.out.split())
    assert outcome.status == 0
    for phrase in PHRASES:
        assert phrase in joined
