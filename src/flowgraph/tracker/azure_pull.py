"""Azure DevOps: the open, the find, the approval and the completion of a pull request, REST
api 7.1, and the answers read.

Pure but for the injected send; no message built here holds the token. A pull request is never
set to complete itself, and its merge never moves the work items it links, since fgraph moves
the counterpart.
"""

import json
from collections.abc import Mapping
from urllib.parse import quote

from flowgraph.development.branch import MAIN
from flowgraph.tracker.azure import API, HOST, Answer, AzureRequest, Send, number, read
from flowgraph.tracker.azure_policy import policy_waited_for
from flowgraph.tracker.port import (
    Abandoned,
    Active,
    ApprovePullRequest,
    Completed,
    CompletePullRequest,
    FindPullRequest,
    MergeKind,
    OpenPullRequest,
    PolicyRefusedError,
    PullRequest,
    PullRequestAsked,
    Repository,
    TrackerError,
)

# The statuses a policy of the repository refuses a vote or a completion with (assumed, S-0283#2).
POLICY = frozenset({400, 403, 409})

# The prefix of the full name of a branch, as a pull request names its source and its target.
HEADS = "refs/heads/"


def _place(repository: Repository) -> str:
    """The organization and the project of the repository, as a url writes them."""
    return f"{HOST}/{quote(repository.organization)}/{quote(repository.project)}"


def _pull_requests(repository: Repository) -> str:
    """The url of the pull requests of the repository."""
    return f"{_place(repository)}/_apis/git/repositories/{quote(repository.name)}/pullrequests"


def pull_request_url(repository: Repository, pull_request_id: int) -> str:
    """The url of the page of the pull request of that id in the repository."""
    return f"{_place(repository)}/_git/{quote(repository.name)}/pullrequest/{pull_request_id}"


def open_request(asked: PullRequestAsked) -> AzureRequest:
    """The POST that opens the pull request asked, linked to its counterpart, or to no work item
    when it has none, never set to complete itself nor to move the work items it links."""
    linked = {} if asked.linked is None else {"workItemRefs": [{"id": number(asked.linked)}]}
    document = {
        "sourceRefName": f"{HEADS}{asked.source}",
        "targetRefName": f"{HEADS}{asked.target}",
        "title": asked.title,
        "description": asked.title,
        **linked,
        "completionOptions": {"transitionWorkItems": False},
    }
    return AzureRequest("POST", f"{_pull_requests(asked.repository)}?{API}", (), document)


def find_request(repository: Repository, branch: str) -> AzureRequest:
    """The GET of the pull requests from the branch to main, of every status."""
    criteria = (
        f"searchCriteria.sourceRefName={quote(HEADS + branch)}"
        f"&searchCriteria.targetRefName={quote(HEADS + MAIN)}&searchCriteria.status=all"
    )
    return AzureRequest("GET", f"{_pull_requests(repository)}?{criteria}&{API}", ())


def identity_request(repository: Repository) -> AzureRequest:
    """The GET of the identity of the owner of the token, through the connection data of the
    organization (a preview version of the api, which 7.1 has not left)."""
    organization = quote(repository.organization)
    return AzureRequest(
        "GET", f"{HOST}/{organization}/_apis/connectionData?api-version=7.1-preview.1", ()
    )


def vote_request(repository: Repository, active: Active, user: str) -> AzureRequest:
    """The PUT that votes 10 (approved) on the pull request as the user."""
    url = f"{_pull_requests(repository)}/{active.number}/reviewers/{quote(user)}?{API}"
    return AzureRequest("PUT", url, (), {"vote": 10})


def complete_request(repository: Repository, active: Active, kind: MergeKind) -> AzureRequest:
    """The PATCH that completes the pull request at its last source commit, never moving the
    work items: with no merge strategy for the default of the repository, so it decides, and
    with noFastForward, a merge commit, for MERGE_COMMIT."""
    options: dict[str, object] = {"transitionWorkItems": False}
    if kind is MergeKind.MERGE_COMMIT:
        options["mergeStrategy"] = "noFastForward"
    document = {
        "status": "completed",
        "lastMergeSourceCommit": {"commitId": active.source_commit},
        "completionOptions": options,
    }
    return AzureRequest(
        "PATCH", f"{_pull_requests(repository)}/{active.number}?{API}", (), document
    )


def _written(request: AzureRequest, answer: Answer) -> None:
    """Read the answer of a vote or a completion; raises PolicyRefusedError with the message of
    the tracker on 400, 403 or 409, and as read does on any other failure."""
    if answer.status in POLICY:
        try:
            said = json.loads(answer.body).get("message")
        except ValueError, AttributeError:
            said = None
        raise PolicyRefusedError(said if isinstance(said, str) else f"returned {answer.status}")
    read(request, answer)


def _id_of(request: AzureRequest, held: Mapping[str, object]) -> int:
    """The id of the pull request held; raises TrackerError naming the call when it has none."""
    pull_request_id = held.get("pullRequestId")
    if not isinstance(pull_request_id, int):
        raise TrackerError(f"{request.method} {request.url} answered no pullRequestId")
    return pull_request_id


def _active(request: AzureRequest, repository: Repository, held: Mapping[str, object]) -> Active:
    """The pull request held as active, with its number and its last source commit; raises
    TrackerError naming the call when the answer has no lastMergeSourceCommit."""
    number_of = _id_of(request, held)
    source = held.get("lastMergeSourceCommit")
    commit = source.get("commitId") if isinstance(source, dict) else None
    if not isinstance(commit, str):
        raise TrackerError(f"{request.method} {request.url} answered no lastMergeSourceCommit")
    project = held.get("repository", {})
    place = project.get("project") if isinstance(project, dict) else None
    project_id = place.get("id") if isinstance(place, dict) else None
    url = pull_request_url(repository, number_of)
    return Active(url, number_of, commit, project_id if isinstance(project_id, str) else "")


def _state_of(
    request: AzureRequest, repository: Repository, held: Mapping[str, object]
) -> PullRequest:
    """The pull request held, by its status; raises TrackerError for a status not known, or a
    completed one with no merge commit."""
    url = pull_request_url(repository, _id_of(request, held))
    status = held.get("status")
    if status == "active":
        return _active(request, repository, held)
    if status == "abandoned":
        return Abandoned(url)
    merge = held.get("lastMergeCommit")
    commit = merge.get("commitId") if isinstance(merge, dict) else None
    if status != "completed" or not isinstance(commit, str):
        raise TrackerError(f"{request.method} {request.url} answered {url} as {status}")
    source = held.get("lastMergeSourceCommit")
    head = source.get("commitId") if isinstance(source, dict) else None
    return Completed(url, commit, head if isinstance(head, str) else "")


def opened_by(send: Send) -> OpenPullRequest:
    """The callable that opens a pull request through send; it answers it active.

    Raises TokenRefusedError on 401, 203 or an answer that is no JSON, TrackerError on any other
    failure or an answer with no id.
    """

    def open_pull_request(asked: PullRequestAsked) -> Active:
        request = open_request(asked)
        held = read(request, send(request))
        return _active(request, asked.repository, held)

    return open_pull_request


def found_by(send: Send) -> FindPullRequest:
    """The callable that finds the latest pull request from a branch to main through send: the
    one of the highest id, none when there is none.

    Raises TokenRefusedError and TrackerError as opened_by does, TrackerError too for a status
    it does not know.
    """

    def find_pull_request(repository: Repository, branch: str) -> PullRequest | None:
        request = find_request(repository, branch)
        listed = read(request, send(request)).get("value")
        pulls = (
            [each for each in listed if isinstance(each, dict)] if isinstance(listed, list) else []
        )
        if not pulls:
            return None
        latest = max(pulls, key=lambda each: _id_of(request, each))
        return _state_of(request, repository, latest)

    return find_pull_request


def approved_by(send: Send) -> ApprovePullRequest:
    """The callable that approves a pull request through send, as the owner of the token: its
    identity is read first, then the vote of 10 is put.

    Raises TokenRefusedError on 401, 203 or an answer that is no JSON, TrackerError on any other
    failure or an identity answered with no id.
    """

    def approve_pull_request(repository: Repository, active: Active) -> None:
        request = identity_request(repository)
        user = read(request, send(request)).get("authenticatedUser")
        user_id = user.get("id") if isinstance(user, dict) else None
        if not isinstance(user_id, str):
            raise TrackerError(f"{request.method} {request.url} answered no authenticatedUser id")
        vote = vote_request(repository, active, user_id)
        _written(vote, send(vote))

    return approve_pull_request


def completed_by(send: Send) -> CompletePullRequest:
    """The callable that completes a pull request through send.

    Raises TokenRefusedError and TrackerError as approved_by does, PolicyRefusedError with what
    the policies wait for (azure_policy) when one refuses the completion.
    """

    def complete_pull_request(repository: Repository, active: Active, kind: MergeKind) -> None:
        request = complete_request(repository, active, kind)
        try:
            _written(request, send(request))
        except PolicyRefusedError as refused:
            policy = policy_waited_for(send, repository, active)
            raise PolicyRefusedError(str(refused), policy) from refused

    return complete_pull_request
