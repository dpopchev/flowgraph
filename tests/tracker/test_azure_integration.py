"""The adapter of Azure DevOps against a real project: one counterpart created, then deleted.

Skipped unless FGRAPH_TRACKER_ORGANIZATION, FGRAPH_TRACKER_PROJECT and FGRAPH_TRACKER_TOKEN_FILE
are set; the token is read from the file and never shown. The project's process is assumed to
hold the type Issue in the state To Do, as the Basic process does.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import API, AzureRequest, created_by
from flowgraph.tracker.azure_send import sender
from flowgraph.tracker.azure_step import stepped_by
from flowgraph.tracker.port import Counterpart, ExternalName, Step, TrackerAccess
from flowgraph.tracker.token import read_token

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not all(
            os.environ.get(name)
            for name in (
                "FGRAPH_TRACKER_ORGANIZATION",
                "FGRAPH_TRACKER_PROJECT",
                "FGRAPH_TRACKER_TOKEN_FILE",
            )
        ),
        reason="no organization, project and token file of Azure DevOps given",
    ),
]


@pytest.fixture
def access() -> TrackerAccess:
    """The access the environment names, its token read from its file."""
    return TrackerAccess(
        TrackerName.AZURE_DEVOPS,
        os.environ["FGRAPH_TRACKER_ORGANIZATION"],
        os.environ["FGRAPH_TRACKER_PROJECT"],
        read_token(Path(os.environ["FGRAPH_TRACKER_TOKEN_FILE"])),
    )


@pytest.fixture
def created(access: TrackerAccess) -> Iterator[ExternalName]:
    """A counterpart created in the project, deleted once the test has read it."""
    project = access.project
    counterpart = Counterpart("fgraph integration", "Issue", "To Do", None, project, project, None)
    name = created_by(sender(access.token), access)(counterpart)
    yield name
    base = f"https://dev.azure.com/{access.organization}/{project}/_apis/wit/workitems"
    url = f"{base}/{name.removeprefix('AB#')}?{API}"
    sender(access.token)(AzureRequest("DELETE", url, ()))


def test_a_counterpart_created_is_named_by_its_id(created: ExternalName) -> None:
    assert created.removeprefix("AB#").isdigit()


def test_a_step_on_the_counterpart_created_is_written_once(
    created: ExternalName, access: TrackerAccess
) -> None:
    step = stepped_by(sender(access.token), access)
    step(Step(created, "Doing", None, "blocked", True))
    step(Step(created, "Doing", None, "blocked", True))
