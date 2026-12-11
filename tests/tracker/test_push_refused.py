"""A push refuses a tracker table with its organization, project, area or iteration unset."""

from pathlib import Path

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.port import TrackerAccess
from tests.tracker.pushed import MAPPING, recorded, run

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
UNSET = {
    "tracker.organization": 'organization = "org"\n',
    "tracker.project": 'project = "Proj"\n',
    "tracker.area": 'area = "Proj"\n',
    "tracker.iteration": 'iteration = "Proj\\\\Sprint 1"\n',
}


@pytest.mark.parametrize("key", UNSET)
def test_a_push_with_a_key_unset_exits_2_naming_it(tmp_path: Path, key: str) -> None:
    tracker = recorded(tmp_path, MAPPING.replace(UNSET[key], ""))
    refused = run(PUSH, tmp_path, tracker)
    assert (refused.status, key in refused.err, refused.out) == (2, True, "")


@pytest.mark.parametrize("key", UNSET)
def test_a_push_with_a_key_unset_opens_no_tracker(tmp_path: Path, key: str) -> None:
    tracker = recorded(tmp_path, MAPPING.replace(UNSET[key], ""))
    run(PUSH, tmp_path, tracker)
    assert (tracker.opened, tracker.created) == ([], [])


def test_the_organization_and_the_project_reach_the_port(tmp_path: Path) -> None:
    tracker = recorded(tmp_path)
    run(PUSH, tmp_path, tracker)
    assert tracker.opened == [TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj")]


def test_the_plan_still_prints_a_dash_for_an_unset_area(tmp_path: Path) -> None:
    tracker = recorded(tmp_path, MAPPING.replace(UNSET["tracker.area"], ""))
    assert "\tDoing\t-\t-\tProj\\Sprint 1\n" in run(["tracker", "plan"], tmp_path, tracker).out
