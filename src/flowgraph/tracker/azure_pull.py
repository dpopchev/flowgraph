"""Azure DevOps: the open and the find of a pull request, REST api 7.1, and the answers read.

Pure but for the injected send; no message built here holds the token. A pull request is never
set to complete itself, and its merge never moves the work items it links, since fgraph moves
the counterpart.
"""

from collections.abc import Mapping
from urllib.parse import quote

from flowgraph.development.branch import MAIN
from flowgraph.tracker.azure import API, HOST, AzureRequest, Send, number, read
from flowgraph.tracker.port import (
    Abandoned,
    Active,
    Completed,
    FindPullRequest,
    OpenPullRequest,
    PullRequest,
    PullRequestAsked,
    Repository,
    TrackerError,
)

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
    """The POST that opens the pull request asked, linked to its counterpart, never set to
    complete itself nor to move the work items it links at its merge."""
    document = {
        "sourceRefName": f"{HEADS}{asked.source}",
        "targetRefName": f"{HEADS}{asked.target}",
        "title": asked.title,
        "description": asked.title,
        "workItemRefs": [{"id": number(asked.linked)}],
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
    return Active(pull_request_url(repository, number_of), number_of, commit)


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
    return Completed(url, commit)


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
