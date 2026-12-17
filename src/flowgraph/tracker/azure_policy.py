"""Azure DevOps: what a policy that refused the completion of a pull request waits for.

The evaluations of the policies of a pull request are read after a refusal (REST api
7.1-preview.1): a blocking build queued or running is worth waiting for, a build failed, a review
and any other policy are not. A refusal with no unmet policy listed is a build to come: the build
passed between the two calls, or the evaluations are not listed yet. Pure but for the injected
send; a read that fails tells nothing.
"""

from collections.abc import Mapping
from urllib.parse import quote

from flowgraph.tracker.azure import HOST, AzureRequest, Send, read
from flowgraph.tracker.port import Active, Policy, Repository, TrackerError

# The id of the type of the build policy, and of the two that ask a person for a review.
BUILD = "0609b952-1397-4640-95ec-e00a01b2c241"
REVIEWS = frozenset(
    {"fa4e907d-c16b-4a4c-9dfa-4906e5d171dd", "fd2167ab-b0be-447a-8ec8-39368250530e"}
)

# The statuses of an evaluation that block no longer, and those of a build that failed; the rest
# (queued, running) is a build still to come.
MET = frozenset({"approved", "notApplicable"})
FAILED = frozenset({"rejected", "broken"})


def evaluations_request(repository: Repository, active: Active) -> AzureRequest:
    """The GET of the evaluations of the policies of the pull request."""
    artifact = f"vstfs:///CodeReview/CodeReviewId/{active.project_id}/{active.number}"
    place = f"{HOST}/{quote(repository.organization)}/{quote(repository.project)}"
    url = f"{place}/_apis/policy/evaluations?artifactId={quote(artifact, safe='')}"
    return AzureRequest("GET", f"{url}&api-version=7.1-preview.1", ())


def _configured(evaluation: Mapping[str, object]) -> Mapping[str, object]:
    """The configuration of the policy an evaluation is of."""
    configuration = evaluation.get("configuration")
    return configuration if isinstance(configuration, dict) else {}


def _unmet(evaluations: object) -> list[Mapping[str, object]]:
    """The evaluations of a policy enabled and blocking that is not met."""
    listed = evaluations if isinstance(evaluations, list) else []
    return [
        each
        for each in listed
        if isinstance(each, dict)
        and each.get("status") not in MET
        and _configured(each).get("isBlocking") is True
        and _configured(each).get("isEnabled") is not False
    ]


def _type_of(evaluation: Mapping[str, object]) -> object:
    """The id of the type of the policy an evaluation is of."""
    kind = _configured(evaluation).get("type")
    return kind.get("id") if isinstance(kind, dict) else None


def policy_of(evaluations: object) -> Policy:
    """What the unmet blocking policies wait for: BUILD_FAILED when a build failed, REVIEW when a
    review is unmet, OTHER for another policy, else BUILD_PENDING (builds alone, queued or
    running, or none unmet, which is a build still to come)."""
    unmet = _unmet(evaluations)
    builds = [each for each in unmet if _type_of(each) == BUILD]
    if any(each.get("status") in FAILED for each in builds):
        return Policy.BUILD_FAILED
    rest = [each for each in unmet if each not in builds]
    if any(_type_of(each) in REVIEWS for each in rest):
        return Policy.REVIEW
    return Policy.OTHER if rest else Policy.BUILD_PENDING


def policy_waited_for(send: Send, repository: Repository, active: Active) -> Policy:
    """What the policies of the pull request wait for, OTHER where the project of the pull request
    is not known or the read fails."""
    if not active.project_id:
        return Policy.OTHER
    request = evaluations_request(repository, active)
    try:
        held = read(request, send(request))
    except TrackerError:
        return Policy.OTHER
    return policy_of(held.get("value"))
