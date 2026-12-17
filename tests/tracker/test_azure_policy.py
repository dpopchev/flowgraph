"""What a policy that refused the completion of a pull request waits for, read from Azure DevOps."""

import json

import pytest

from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_policy import BUILD, REVIEWS, policy_of
from flowgraph.tracker.azure_pull import completed_by
from flowgraph.tracker.port import Active, MergeKind, Policy, PolicyRefusedError, Repository

pytestmark = pytest.mark.edge

REPOSITORY = Repository("org", "Proj", "repo")
ACTIVE = Active("https://dev.azure.com/org/x/pullrequest/5", 5, "ab12", "proj-guid")
REVIEW = next(iter(REVIEWS))


def evaluation(kind: str, status: str, blocking: bool = True) -> dict[str, object]:
    """An evaluation of a policy of that type id, in that status."""
    configuration = {"isBlocking": blocking, "isEnabled": True, "type": {"id": kind}}
    return {"status": status, "configuration": configuration}


@pytest.mark.parametrize(
    ("evaluations", "policy"),
    [
        ([evaluation(BUILD, "queued")], Policy.BUILD_PENDING),
        ([evaluation(BUILD, "running")], Policy.BUILD_PENDING),
        ([evaluation(BUILD, "rejected")], Policy.BUILD_FAILED),
        ([evaluation(BUILD, "broken")], Policy.BUILD_FAILED),
        ([evaluation(BUILD, "queued"), evaluation(REVIEW, "queued")], Policy.REVIEW),
        ([evaluation(BUILD, "approved"), evaluation(REVIEW, "rejected")], Policy.REVIEW),
        ([evaluation(BUILD, "queued", blocking=False)], Policy.BUILD_PENDING),
        ([evaluation("other-type", "queued")], Policy.OTHER),
        ([evaluation(BUILD, "queued"), evaluation("other-type", "queued")], Policy.OTHER),
        ([evaluation(BUILD, "approved")], Policy.BUILD_PENDING),
        ([], Policy.BUILD_PENDING),
    ],
)
def test_the_evaluations_say_what_the_policy_waits_for(
    evaluations: list[dict[str, object]], policy: Policy
) -> None:
    assert policy_of(evaluations) is policy


def refused_with(
    evaluations: Answer, active: Active = ACTIVE
) -> tuple[PolicyRefusedError, list[AzureRequest]]:
    """The refusal a completion raises, and the requests sent, the tracker giving the answers."""
    sent: list[AzureRequest] = []
    answers = [Answer(409, json.dumps({"message": "build"}).encode()), evaluations]

    def send(request: AzureRequest) -> Answer:
        sent.append(request)
        return answers.pop(0)

    with pytest.raises(PolicyRefusedError) as raised:
        completed_by(send)(REPOSITORY, active, MergeKind.REPOSITORY_DEFAULT)
    return raised.value, sent


def listed(evaluations: object) -> Answer:
    """The answer of the tracker that lists these evaluations."""
    return Answer(200, json.dumps({"value": evaluations}).encode())


def test_a_refused_completion_reads_the_evaluations_of_the_pull_request() -> None:
    _, sent = refused_with(listed([evaluation(BUILD, "queued")]))
    assert sent[1].url == (
        "https://dev.azure.com/org/Proj/_apis/policy/evaluations?artifactId="
        "vstfs%3A%2F%2F%2FCodeReview%2FCodeReviewId%2Fproj-guid%2F5&api-version=7.1-preview.1"
    )


def test_a_refused_completion_carries_what_the_build_waits_for() -> None:
    refused, _ = refused_with(listed([evaluation(BUILD, "queued")]))
    assert refused.policy is Policy.BUILD_PENDING


def test_a_refused_completion_keeps_the_message_of_the_tracker() -> None:
    refused, _ = refused_with(listed([evaluation(BUILD, "queued")]))
    assert "build" in str(refused)


def test_the_build_that_passed_between_the_two_calls_is_one_to_come() -> None:
    refused, _ = refused_with(listed([evaluation(BUILD, "approved")]))
    assert refused.policy is Policy.BUILD_PENDING


def test_evaluations_not_listed_yet_are_a_build_to_come() -> None:
    refused, _ = refused_with(listed([]))
    assert refused.policy is Policy.BUILD_PENDING


def test_a_read_that_fails_is_another_policy() -> None:
    refused, _ = refused_with(Answer(500, b"{}"))
    assert refused.policy is Policy.OTHER


def test_a_pull_request_of_no_known_project_reads_nothing_more() -> None:
    sent: list[AzureRequest] = []

    def send(request: AzureRequest) -> Answer:
        sent.append(request)
        return Answer(409, b"{}")

    with pytest.raises(PolicyRefusedError) as raised:
        completed_by(send)(REPOSITORY, Active("u", 5, "ab12"), MergeKind.REPOSITORY_DEFAULT)
    assert (len(sent), raised.value.policy) == (1, Policy.OTHER)
