"""B-0219: a last push of main the remote refuses keeps the lines of the landing.

Run end to end on the fake of the port of git, whose origin takes the first push of the landing
and refuses the second. The refusal and its exit status are those it had when the lines were lost.
"""

from pathlib import Path

import pytest

from tests.functional.land_setup import DEVELOPMENT, LAND, PUSH, fgraph, ready
from tests.functional.test_land_last_push_refused import refusing_second_push
from tests.tracker.landing import UNCHECKED_WARNING

pytestmark = pytest.mark.functional

HAND = "run git push origin refs/heads/main:refs/heads/main"


def test_a_refused_last_push_prints_the_lines_of_the_landing_before_the_refusal(
    tmp_path: Path,
) -> None:
    repo = ready(tmp_path, PUSH, DEVELOPMENT)
    refusing_second_push(repo)
    landed = fgraph(LAND, repo.checkout, repo)
    lines = landed.out.splitlines()
    assert (lines[0].startswith("landed S-0001 at "), lines[1:]) == (
        True,
        ["run: an action -> another", "pushed main to origin"],
    )


def test_a_refused_last_push_ends_as_before_on_the_error_output_with_the_status_2(
    tmp_path: Path,
) -> None:
    repo = ready(tmp_path, PUSH, DEVELOPMENT)
    refusing_second_push(repo)
    landed = fgraph(LAND, repo.checkout, repo)
    at = landed.out.splitlines()[0].removeprefix("landed S-0001 at ")
    said = f"S-0001 is landed at {at}, main is not pushed -- {HAND}\n"
    assert (
        landed.status,
        landed.err.startswith(f"{UNCHECKED_WARNING}fgraph: error: git push"),
        landed.err.endswith(said),
    ) == (2, True, True)
