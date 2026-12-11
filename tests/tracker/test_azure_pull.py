"""The pull request calls to Azure DevOps a landing sends, and the answers it reads, offline."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest, content_type, request_json
from flowgraph.tracker.azure_pull import found_by, opened_by
from flowgraph.tracker.azure_send import open_azure
from flowgraph.tracker.port import (
    Abandoned,
    Active,
    Completed,
    ExternalName,
    PullRequestAsked,
    Repository,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

pytestmark = pytest.mark.edge

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
REPOSITORY = Repository("org", "My Proj", "repo")
BRANCH = "wi/S-0001-a-slug"
ASKED = PullRequestAsked(REPOSITORY, BRANCH, "main", "S-0001 A story", ExternalName("AB#12"))
API = "https://dev.azure.com/org/My%20Proj/_apis/git/repositories/repo/pullrequests"
FOUND = (
    f"{API}?searchCriteria.sourceRefName=refs/heads/{BRANCH}"
    "&searchCriteria.targetRefName=refs/heads/main&searchCriteria.status=all&api-version=7.1"
)
WEB = "https://dev.azure.com/org/My%20Proj/_git/repo/pullrequest"


ACTIVE5 = {"pullRequestId": 5, "lastMergeSourceCommit": {"commitId": "ab12"}}


def json_answer(value: object, status: int = 200) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(status, json.dumps(value).encode())


def listed(*pulls: dict[str, object]) -> Answer:
    """The answer of a find: the pull requests listed."""
    return json_answer({"value": list(pulls), "count": len(pulls)})


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def opened(answer: Answer) -> tuple[Active, FakeSend]:
    """Open the pull request asked through a fake send giving the answer."""
    send = FakeSend([answer])
    return opened_by(send)(ASKED), send


def found(answer: Answer) -> object:
    """Find the pull request of the branch through a fake send giving the answer."""
    return found_by(FakeSend([answer]))(REPOSITORY, BRANCH)


class TestTheOpenOfAPullRequest:
    @pytest.fixture
    def sent(self) -> AzureRequest:
        return opened(json_answer(ACTIVE5))[1].sent[0]

    def test_it_is_a_post_to_the_pull_requests_of_the_repository(self, sent: AzureRequest) -> None:
        assert (sent.method, sent.url) == ("POST", f"{API}?api-version=7.1")

    def test_its_document_links_the_counterpart_and_never_completes_itself(
        self, sent: AzureRequest
    ) -> None:
        assert sent.document == {
            "sourceRefName": f"refs/heads/{BRANCH}",
            "targetRefName": "refs/heads/main",
            "title": "S-0001 A story",
            "description": "S-0001 A story",
            "workItemRefs": [{"id": "12"}],
            "completionOptions": {"transitionWorkItems": False},
        }


def test_an_open_answers_the_pull_request_active_at_its_url() -> None:
    assert opened(json_answer(ACTIVE5))[0] == Active(f"{WEB}/5", 5, "ab12")


def test_an_open_answered_with_no_id_raises() -> None:
    with pytest.raises(TrackerError):
        opened(json_answer({}))


def test_a_find_is_a_get_by_the_source_and_the_target_of_every_status() -> None:
    send = FakeSend([listed()])
    found_by(send)(REPOSITORY, BRANCH)
    assert [(each.method, each.url) for each in send.sent] == [("GET", FOUND)]


def test_a_find_of_none_answers_none() -> None:
    assert found(listed()) is None


def test_a_find_takes_the_highest_id_as_the_latest() -> None:
    active = {**ACTIVE5, "pullRequestId": 3, "status": "active"}
    pulls = (active, {"pullRequestId": 1, "status": "abandoned"})
    assert found(listed(*pulls)) == Active(f"{WEB}/3", 3, "ab12")


def test_a_find_of_a_completed_one_answers_its_merge_commit() -> None:
    pull = {"pullRequestId": 2, "status": "completed", "lastMergeCommit": {"commitId": "ab12"}}
    assert found(listed(pull)) == Completed(f"{WEB}/2", "ab12")


def test_a_find_of_an_abandoned_one_answers_it_abandoned() -> None:
    assert found(listed({"pullRequestId": 4, "status": "abandoned"})) == Abandoned(f"{WEB}/4")


def test_a_completed_one_with_no_merge_commit_raises() -> None:
    with pytest.raises(TrackerError):
        found(listed({"pullRequestId": 2, "status": "completed"}))


@pytest.mark.parametrize(
    "answer",
    [Answer(401, b""), Answer(203, b"<html>sign in</html>"), Answer(200, b"<html>sign in</html>")],
    ids=["401", "203", "no-json"],
)
def test_a_refused_token_raises_token_refused(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError):
        found(answer)


def test_a_document_is_sent_as_its_json() -> None:
    request = AzureRequest("POST", API, (), {"title": "a"})
    assert request_json(request) == b'{"title": "a"}'


def test_a_document_is_sent_as_application_json() -> None:
    assert content_type(AzureRequest("POST", API, (), {"title": "a"})) == "application/json"


def test_a_json_patch_is_sent_as_application_json_patch() -> None:
    assert content_type(AzureRequest("PATCH", API, ())) == "application/json-patch+json"


def test_open_azure_gives_the_open_and_the_find_of_a_pull_request() -> None:
    port = open_azure(ACCESS)
    names = (port.open_pull_request.__name__, port.find_pull_request.__name__)
    assert names == ("open_pull_request", "find_pull_request")


def test_an_active_pull_request_with_no_source_commit_raises() -> None:
    with pytest.raises(TrackerError):
        found(listed({"pullRequestId": 3, "status": "active"}))
