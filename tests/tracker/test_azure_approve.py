"""The approval and the completion of a pull request sent to Azure DevOps, offline."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_pull import approved_by, completed_by
from flowgraph.tracker.azure_send import open_azure
from flowgraph.tracker.port import (
    Active,
    MergeKind,
    PolicyRefusedError,
    Repository,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

pytestmark = pytest.mark.edge

TOKEN = "made-up-token"
REPOSITORY = Repository("org", "My Proj", "repo")
ACTIVE = Active("https://dev.azure.com/org/x/pullrequest/5", 5, "ab12")
API = "https://dev.azure.com/org/My%20Proj/_apis/git/repositories/repo/pullrequests/5"
IDENTITY = {"authenticatedUser": {"id": "user-1"}}


def json_answer(value: object, status: int = 200) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(status, json.dumps(value).encode())


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def approved(*answers: Answer) -> FakeSend:
    """Approve the pull request through a fake send giving the answers."""
    send = FakeSend(list(answers))
    approved_by(send)(REPOSITORY, ACTIVE)
    return send


def completed(answer: Answer) -> FakeSend:
    """Complete the pull request through a fake send giving the answer."""
    send = FakeSend([answer])
    completed_by(send)(REPOSITORY, ACTIVE, MergeKind.REPOSITORY_DEFAULT)
    return send


class TestTheApproval:
    @pytest.fixture
    def sent(self) -> list[AzureRequest]:
        return approved(json_answer(IDENTITY), json_answer({"vote": 10})).sent

    def test_it_reads_the_identity_of_the_owner_of_the_token_first(
        self, sent: list[AzureRequest]
    ) -> None:
        assert (sent[0].method, sent[0].url) == (
            "GET",
            "https://dev.azure.com/org/_apis/connectionData?api-version=7.1-preview.1",
        )

    def test_it_puts_the_vote_of_10_as_that_user(self, sent: list[AzureRequest]) -> None:
        assert (sent[1].method, sent[1].url, sent[1].document) == (
            "PUT",
            f"{API}/reviewers/user-1?api-version=7.1",
            {"vote": 10},
        )


def test_an_identity_with_no_id_raises() -> None:
    with pytest.raises(TrackerError, match="no authenticatedUser id"):
        approved(json_answer({}))


class TestTheCompletion:
    @pytest.fixture
    def sent(self) -> AzureRequest:
        return completed(json_answer({"status": "completed"})).sent[0]

    def test_it_is_a_patch_of_the_pull_request(self, sent: AzureRequest) -> None:
        assert (sent.method, sent.url) == ("PATCH", f"{API}?api-version=7.1")

    def test_its_document_holds_the_source_commit_and_no_merge_strategy(
        self, sent: AzureRequest
    ) -> None:
        assert sent.document == {
            "status": "completed",
            "lastMergeSourceCommit": {"commitId": "ab12"},
            "completionOptions": {"transitionWorkItems": False},
        }


@pytest.mark.parametrize("answer", [Answer(401, b""), Answer(203, b"<html>"), Answer(200, b"x")])
def test_a_refused_token_raises_token_refused_with_no_token_in_it(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError) as raised:
        completed(answer)
    assert TOKEN not in str(raised.value)


def test_open_azure_gives_the_approval_and_the_completion() -> None:
    port = open_azure(TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", TOKEN))
    names = (port.approve_pull_request.__name__, port.complete_pull_request.__name__)
    assert names == ("approve_pull_request", "complete_pull_request")


def test_the_token_is_in_no_request() -> None:
    sent = approved(json_answer(IDENTITY), json_answer({})).sent
    assert TOKEN not in repr(sent)


@pytest.mark.parametrize("status", [400, 403, 409])
def test_a_vote_a_policy_refuses_raises_with_the_message_of_the_tracker(status: int) -> None:
    refused = json_answer({"message": "policy says no"}, status)
    with pytest.raises(PolicyRefusedError, match="policy says no"):
        approved(json_answer(IDENTITY), refused)


@pytest.mark.parametrize("status", [400, 403, 409])
def test_a_completion_a_policy_refuses_raises_policy_refused(status: int) -> None:
    with pytest.raises(PolicyRefusedError, match=f"returned {status}"):
        completed(Answer(status, b"not json"))
