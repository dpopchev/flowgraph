"""The source commit of a merged pull request, read from Azure DevOps.

A completed pull request holds the full sha of the last commit of its source branch, empty when the
answer gave none. The send is a fake: no request leaves the process.
"""

import json

import pytest

from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_pull import found_by
from flowgraph.tracker.port import Completed, Repository

pytestmark = pytest.mark.edge

REPOSITORY = Repository("org", "Proj", "repo")


def merged(**extra: object) -> dict[str, object]:
    """The answer of Azure DevOps for the completed pull request 2, with what is added."""
    return {
        "pullRequestId": 2,
        "status": "completed",
        "lastMergeCommit": {"commitId": "ab12"},
        **extra,
    }


def completed(held: dict[str, object]) -> Completed:
    """The completed pull request the adapter finds in an answer that lists the one given."""

    def send(_: AzureRequest) -> Answer:
        return Answer(200, json.dumps({"value": [held]}).encode())

    found = found_by(send)(REPOSITORY, "wi/branch")
    assert isinstance(found, Completed)
    return found


def test_a_merged_pull_request_holds_the_last_commit_of_its_source() -> None:
    held = merged(lastMergeSourceCommit={"commitId": "cd34"})
    assert completed(held).source_commit == "cd34"


def test_a_merged_pull_request_with_no_source_commit_holds_none() -> None:
    assert completed(merged()).source_commit == ""


def test_a_source_commit_with_no_text_holds_none() -> None:
    assert completed(merged(lastMergeSourceCommit={"commitId": 7})).source_commit == ""


def test_the_source_commit_is_not_compared() -> None:
    held = merged(lastMergeSourceCommit={"commitId": "cd34"})
    assert completed(held) == Completed(completed(held).url, "ab12")
