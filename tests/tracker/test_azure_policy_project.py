"""The project of a pull request, read from Azure DevOps down to the evaluations asked.

A pull request found or opened through the adapter holds the id of its project; when its completion
is refused, the evaluations are asked under that id, and what they hold says what the refusal
waits for. The send is a fake: no request leaves the process.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field

import pytest

from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_policy import BUILD
from flowgraph.tracker.azure_pull import completed_by, found_by, opened_by
from flowgraph.tracker.port import (
    Active,
    MergeKind,
    Policy,
    PolicyRefusedError,
    PullRequestAsked,
    Repository,
)

pytestmark = pytest.mark.edge

REPOSITORY = Repository("org", "Proj", "repo")
ASKED = PullRequestAsked(REPOSITORY, "wi/branch", "main", "a title", None)
ARTIFACT = "vstfs%3A%2F%2F%2FCodeReview%2FCodeReviewId%2Fproj-guid%2F7"


def pull(project: object = None) -> dict[str, object]:
    """The answer of Azure DevOps for the active pull request 7, in the project given."""
    held: dict[str, object] = {
        "pullRequestId": 7,
        "status": "active",
        "lastMergeSourceCommit": {"commitId": "ab12"},
    }
    if project is not None:
        held["repository"] = {"project": project}
    return held


def answer(value: object, status: int = 200) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(status, json.dumps(value).encode())


def evaluations(status: str) -> Answer:
    """The answer that lists one blocking build in that status."""
    configuration = {"isBlocking": True, "isEnabled": True, "type": {"id": BUILD}}
    return answer({"value": [{"status": status, "configuration": configuration}]})


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list[AzureRequest])

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def found(send: FakeSend) -> Active:
    """The pull request found by the adapter through the send."""
    held = found_by(send)(REPOSITORY, "wi/branch")
    assert isinstance(held, Active)
    return held


def opened(send: FakeSend) -> Active:
    """The pull request opened by the adapter through the send."""
    return opened_by(send)(ASKED)


HOW = [
    pytest.param(found, lambda held: answer({"value": [held]}), id="found"),
    pytest.param(opened, answer, id="opened"),
]


def refusal(
    how: Callable[[FakeSend], Active],
    given: Callable[[dict[str, object]], Answer],
    project: object,
    *then: Answer,
) -> tuple[PolicyRefusedError, FakeSend]:
    """The refusal of the completion of a pull request got through how, and the send used; the
    answers after the pull request are the refusal and then those given."""
    send = FakeSend([given(pull(project)), answer({"message": "build"}, 409), *then])
    active = how(send)
    with pytest.raises(PolicyRefusedError) as raised:
        completed_by(send)(REPOSITORY, active, MergeKind.REPOSITORY_DEFAULT)
    return raised.value, send


@pytest.mark.parametrize(("how", "given"), HOW)
def test_the_evaluations_are_asked_under_the_id_of_the_project_of_the_pull_request(
    how: Callable[[FakeSend], Active], given: Callable[[dict[str, object]], Answer]
) -> None:
    _, send = refusal(how, given, {"id": "proj-guid"}, evaluations("queued"))
    assert f"artifactId={ARTIFACT}&" in send.sent[-1].url


@pytest.mark.parametrize(("how", "given"), HOW)
def test_the_next_request_after_the_refusal_is_the_get_of_the_evaluations(
    how: Callable[[FakeSend], Active], given: Callable[[dict[str, object]], Answer]
) -> None:
    _, send = refusal(how, given, {"id": "proj-guid"}, evaluations("queued"))
    assert (send.sent[-1].method, "/_apis/policy/evaluations?" in send.sent[-1].url) == (
        "GET",
        True,
    )


@pytest.mark.parametrize(
    ("status", "policy"),
    [
        ("queued", Policy.BUILD_PENDING),
        ("running", Policy.BUILD_PENDING),
        ("rejected", Policy.BUILD_FAILED),
    ],
)
def test_the_refusal_says_what_the_evaluations_hold(status: str, policy: Policy) -> None:
    refused, _ = refusal(opened, answer, {"id": "proj-guid"}, evaluations(status))
    assert refused.policy is policy


@pytest.mark.parametrize("project", [None, {}, {"id": 5}], ids=["none", "no id", "id not text"])
def test_an_answer_with_no_project_asks_no_evaluations_and_says_another_policy(
    project: object,
) -> None:
    refused, send = refusal(opened, answer, project)
    assert (len(send.sent), refused.policy) == (2, Policy.OTHER)


@pytest.mark.parametrize("status", [401, 500])
def test_an_evaluations_read_that_fails_leaves_the_refusal_as_it_was(status: int) -> None:
    refused, _ = refusal(opened, answer, {"id": "proj-guid"}, Answer(status, b"{}"))
    assert (str(refused), refused.policy) == ("build", Policy.OTHER)
