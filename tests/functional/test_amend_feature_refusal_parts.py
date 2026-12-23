"""The refusal of a part a Feature does not take lists the parts as that of a Story does.

The parts an amend gives a Feature that it does not take are named with commas and an `or` before
the last, as the refusal of a Story names its own: `observed, expected, steps or seen_on`. A Story
amended by the same parts keeps its line. Run end to end on a record in a temporary directory,
through the file adapters.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, runs

pytestmark = pytest.mark.functional

ADD_FEATURE = ["add", "feature", "Orders ship", "--criterion", "An order ships"]
ADD_STORY = ["add", "story", "a title", "--given", "a state", "--when", "an action", "--then", "x"]
AMEND_PARTS = ["--observed", "o", "--expected", "e", "--steps", "s", "--seen-on", "0.3.0"]
FEATURE_LINE = (
    "fgraph: error: F-0001 has no observed, expected, steps or seen_on: "
    "a Feature is amended by its title, its description, its criteria and its terms"
)
STORY_LINE = (
    "fgraph: error: S-0001 has no observed, expected, steps or seen_on: "
    "it states a Given / When / Then"
)


def refused(outcome: Outcome) -> tuple[int, str]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1]


def test_a_feature_amended_by_defect_parts_is_refused_with_or_before_the_last(
    tmp_path: Path,
) -> None:
    outcome = runs(tmp_path, ADD_FEATURE, ["amend", "F-0001", *AMEND_PARTS])
    assert refused(outcome) == (2, FEATURE_LINE)


def test_a_story_amended_by_the_same_parts_keeps_its_line(tmp_path: Path) -> None:
    outcome = runs(tmp_path, ADD_STORY, ["amend", "S-0001", *AMEND_PARTS])
    assert refused(outcome) == (2, STORY_LINE)
