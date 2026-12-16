"""The criterion of B-0179: the help of land says what a landing prints and does after its merge.

Run through `run` in a directory that holds no record: the help of a command needs none.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

PHRASES = [
    "run: WHEN -> THEN",
    "starts the next work item of the Feature",
    "not started: WHY",
    "pushed main to REMOTE",
    "carried N commits of the record to main by its record-pull-request URL at SHA",
    "tagged TAG at SHA",
    "installed: CMD passed",
    "no installed line under delivery.install_at = release",
]


def test_the_help_of_land_says_what_a_landing_prints_after_its_merge() -> None:
    outcome: Outcome = fgraph(
        ["land", "--help"], Path("/work"), record=False, is_dir=lambda _: False
    )
    joined = " ".join(outcome.out.split())
    assert outcome.status == 0
    for phrase in PHRASES:
        assert phrase in joined
