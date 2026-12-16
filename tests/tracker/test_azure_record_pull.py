"""A record-pull-request sent to Azure DevOps, offline: opened linked to no work item and
completed with a merge commit, beside the request of a landing, which is unchanged."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_pull import completed_by, opened_by
from flowgraph.tracker.port import (
    Active,
    ExternalName,
    MergeKind,
    PullRequestAsked,
    Repository,
)

pytestmark = pytest.mark.edge

REPOSITORY = Repository("org", "My Proj", "repo")
ACTIVE = Active("https://dev.azure.com/org/x/pullrequest/5", 5, "ab12")
ACTIVE5 = {"pullRequestId": 5, "lastMergeSourceCommit": {"commitId": "ab12"}}
RECORD = PullRequestAsked(REPOSITORY, "fgraph/record", "main", "the record", None)
LANDING = PullRequestAsked(
    REPOSITORY, "wi/S-0001-a-slug", "main", "S-0001 A story", ExternalName("AB#12")
)


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def json_answer(value: object) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(200, json.dumps(value).encode())


def opened(asked: PullRequestAsked) -> AzureRequest:
    """The request that opens the pull request asked, through a fake send."""
    send = FakeSend([json_answer(ACTIVE5)])
    opened_by(send)(asked)
    return send.sent[0]


def completed(kind: MergeKind) -> AzureRequest:
    """The request that completes the pull request with that kind of merge, through a fake send."""
    send = FakeSend([json_answer({"status": "completed"})])
    completed_by(send)(REPOSITORY, ACTIVE, kind)
    return send.sent[0]


def test_a_pull_request_linked_to_no_work_item_is_opened_with_no_work_item_refs() -> None:
    assert opened(RECORD).document == {
        "sourceRefName": "refs/heads/fgraph/record",
        "targetRefName": "refs/heads/main",
        "title": "the record",
        "description": "the record",
        "completionOptions": {"transitionWorkItems": False},
    }


def test_the_pull_request_of_a_landing_is_opened_linked_to_its_counterpart() -> None:
    assert opened(LANDING).document == {
        "sourceRefName": "refs/heads/wi/S-0001-a-slug",
        "targetRefName": "refs/heads/main",
        "title": "S-0001 A story",
        "description": "S-0001 A story",
        "workItemRefs": [{"id": "12"}],
        "completionOptions": {"transitionWorkItems": False},
    }


def test_a_completion_with_a_merge_commit_asks_no_fast_forward() -> None:
    assert completed(MergeKind.MERGE_COMMIT).document == {
        "status": "completed",
        "lastMergeSourceCommit": {"commitId": "ab12"},
        "completionOptions": {"transitionWorkItems": False, "mergeStrategy": "noFastForward"},
    }


def test_a_completion_with_the_default_of_the_repository_asks_no_merge_strategy() -> None:
    assert completed(MergeKind.REPOSITORY_DEFAULT).document == {
        "status": "completed",
        "lastMergeSourceCommit": {"commitId": "ab12"},
        "completionOptions": {"transitionWorkItems": False},
    }
