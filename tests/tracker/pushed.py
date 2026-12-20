"""A record pushed to a fake tracker: a Feature, a started Story under it and a removed Bug.

The fake of the port of the tracker records each counterpart it is asked to create and names
them AB#1, AB#2 and on, in the order they come, and each pull request it is asked to open; no
socket is opened.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from flowgraph.cli import read_config
from flowgraph.tracker.port import (
    Active,
    Completed,
    Counterpart,
    ExternalName,
    GoneError,
    MergeKind,
    Port,
    PullRequest,
    PullRequestAsked,
    Repository,
    Seen,
    Step,
    Text,
    TrackerAccess,
    TrackerError,
)
from flowgraph.tracker.port_team import TeamDefaults
from tests.functional.command import Outcome, fgraph

AT = datetime(2026, 1, 1, 12, tzinfo=UTC)

# The tracker table of the record: every kind and bucket mapped, a tag for a Story alone, the
# area, the iteration, the organization and the project set; recorded adds the token file.
MAPPING = (
    "[tracker]\n"
    'name = "azure-devops"\n'
    '"type-feature" = "Epic"\n"type-story" = "Issue"\n"type-bug" = "Bug"\n'
    '"state-backlog" = "To Do"\n"state-in-progress" = "Doing"\n'
    '"state-completed" = "Done"\n"state-removed" = "Removed"\n'
    '"tag-story" = "story"\n'
    'area = "Proj"\niteration = "Proj\\\\Sprint 1"\n'
    'organization = "org"\nproject = "Proj"\n'
)

# The token a test writes to its token file: a made-up value, never one of a tracker.
TOKEN = "made-up-token-0123456789"

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
SETUP = (
    ["add", "feature", "A feature", "--criterion", "a criterion"],
    ["add", "story", "A story", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "A task", "--parent", "S-0001", "--output", "a file"],
    ["start", "F-0001"],
    [
        *("add", "bug", "A bug", "--observed", "it fails", "--expected", "it runs"),
        *("--steps", "run it", "--seen-on", "0.1.0"),
    ],
    ["remove", "B-0001", "--reason", "not a bug"],
)


@dataclass
class FakeTracker:
    """A tracker that records what it is opened with and each counterpart it creates."""

    opened: list[TrackerAccess] = field(default_factory=list)
    created: list[Counterpart] = field(default_factory=list)
    stepped: list[Step] = field(default_factory=list)
    held: dict[str, tuple[str, frozenset[str]]] = field(default_factory=dict)
    asked: list[PullRequestAsked] = field(default_factory=list)
    pulls: list[PullRequest] = field(default_factory=list)
    """The state of each pull request asked, in the same order; a test may set one."""
    approved: list[Active] = field(default_factory=list)
    completed: list[Active] = field(default_factory=list)
    kinds: list[MergeKind] = field(default_factory=list[MergeKind])
    """The kind of merge each completion asked, in the order of completed."""
    calls: list[str] = field(default_factory=list)
    """The approvals, completions, reads and writes of text asked, in order, as "approve",
    "complete", "read" and "write_text"."""
    refuses: dict[str, TrackerError] = field(default_factory=dict)
    """The error each call, named as in calls, raises instead of being kept."""
    seen: tuple[Seen, ...] = ()
    """The counterparts the tracker holds now, as read_all gives them; a test sets them."""
    merges: Callable[[PullRequestAsked], str] | None = None
    """What merges a pull request on the origin when it is completed: gives the merge commit."""
    lags: int = 0
    """The reads a completed pull request answers still active before it reads merged, as a
    completion Azure DevOps queues does; zero merges it at once."""
    queued: dict[int, int] = field(default_factory=dict)
    """The reads each completed pull request still answers active, by its number."""
    texts: list[Text] = field(default_factory=list)
    """Each text a counterpart is put back to, in order."""
    gives: TeamDefaults = field(default_factory=lambda: TeamDefaults(None, None))
    """The defaults the team read gives; a team giving none unless a test gives some."""
    read: list[str] = field(default_factory=list)
    """Each team the team read is asked for, in order."""
    areas: list[str] = field(default_factory=list)
    """Each area the counterparts are read under, in order."""
    failure: TrackerError | None = None
    """The error the team read raises instead of giving the defaults, when set."""
    gone: frozenset[str] = frozenset()
    """The names of the counterparts the tracker does not hold: a step of one raises GoneError,
    as the port of Azure DevOps does for a 404 to the read."""

    def open(self, access: TrackerAccess) -> Port:
        """Open the tracker: the access is kept, and the calls of this fake given."""
        self.opened.append(access)
        return Port(
            self.create,
            self.step,
            self.open_pull_request,
            self.find_pull_request,
            self.approve_pull_request,
            self.complete_pull_request,
            self.read_all,
            self.write_text,
            read_team=self.read_team,
        )

    def read_team(self, team: str) -> TeamDefaults:
        """Keep the team asked for and give its defaults, or raise the failure the test set."""
        self.read.append(team)
        if self.failure is not None:
            raise self.failure
        return self.gives

    def write_text(self, text: Text) -> None:
        """Keep the text; the write is recorded as "write_text", and may be refused."""
        self._raise("write_text")
        self.calls.append("write_text")
        self.texts.append(text)

    def read_all(self, area: str) -> tuple[Seen, ...]:
        """The counterparts seen; the read is recorded as "read", and may be refused."""
        self._raise("read")
        self.calls.append("read")
        self.areas.append(area)
        return self.seen

    def _raise(self, call: str) -> None:
        """Raise the error the test set for the call, if any."""
        if call in self.refuses:
            raise self.refuses[call]

    def approve_pull_request(self, repository: Repository, active: Active) -> None:
        """Keep the pull request approved."""
        self._raise("approve")
        self.calls.append("approve")
        self.approved.append(active)

    def complete_pull_request(
        self, repository: Repository, active: Active, kind: MergeKind
    ) -> None:
        """Keep the pull request completed and the kind of merge asked; with a merge hook, it is
        merged on the origin."""
        self._raise("complete")
        self.calls.append("complete")
        self.completed.append(active)
        self.kinds.append(kind)
        if self.merges is not None:
            asked = self.asked[active.number - 1]
            self.pulls[active.number - 1] = Completed(active.url, self.merges(asked))
            self.queued[active.number - 1] = self.lags

    def open_pull_request(self, asked: PullRequestAsked) -> Active:
        """Keep the pull request asked; it is active, its id its place among those asked."""
        self.asked.append(asked)
        active = Active(pull_request_url(asked, len(self.asked)), len(self.asked), "c0ffee")
        self.pulls.append(active)
        return active

    def find_pull_request(self, repository: Repository, branch: str) -> PullRequest | None:
        """The state of the latest pull request asked from the branch in the repository."""
        numbers = [
            index
            for index, asked in enumerate(self.asked)
            if asked.repository == repository and asked.source == branch
        ]
        if not numbers:
            return None
        pull = self.pulls[numbers[-1]]
        if isinstance(pull, Completed) and self.queued.get(numbers[-1], 0) > 0:
            self.queued[numbers[-1]] -= 1
            return Active(pull.url, numbers[-1] + 1, "c0ffee")
        return pull

    def step(self, each: Step) -> None:
        """Keep the state and the tags of the name, a state read_as lists left as it is; a write
        is recorded only when they differ; a counterpart gone raises GoneError."""
        if each.name in self.gone:
            raise GoneError(f"GET {each.name} returned 404")
        before = self.held.get(each.name, ("", frozenset[str]()))
        tags = {tag for tag in (each.kind_tag,) if tag is not None}
        tags |= {each.blocked_tag} if each.blocked else set()
        after = (before[0] if before[0] in each.read_as else each.state, frozenset(tags))
        if after != before:
            self.stepped.append(each)
            self.held[each.name] = after

    def create(self, counterpart: Counterpart) -> ExternalName:
        """Keep the counterpart; its name is AB# and its place among those created."""
        self.created.append(counterpart)
        return ExternalName(f"AB#{len(self.created)}")


@dataclass
class Guarding(FakeTracker):
    """A tracker that honours Step.accepted and Step.read_as, as the port of Azure DevOps does: a
    counterpart it holds in a state neither the step's, an accepted one nor one read_as lists is
    left as it is, its state returned."""

    def step(self, each: Step) -> str | None:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Leave a held counterpart in an unaccepted state; step any other."""
        held = self.held.get(each.name)
        if each.accepted and held and held[0] not in (each.state, *each.accepted, *each.read_as):
            return held[0]
        super().step(each)
        return None


def pull_request_url(asked: PullRequestAsked, number: int) -> str:
    """The url of the pull request of that id in the repository asked, as Azure DevOps gives it."""
    where = asked.repository
    return (
        f"https://dev.azure.com/{where.organization}/{where.project}/_git/{where.name}"
        f"/pullrequest/{number}"
    )


def run(argv: list[str], cwd: Path, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd at a fixed time, the configuration read, the fake tracker given."""
    return fgraph(
        argv,
        cwd,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
        wait=lambda _: None,
        width=lambda: None,
    )


def token_line(cwd: Path, token: str = TOKEN) -> str:
    """Write the token to a file in cwd: the line of the tracker table that names that file."""
    (cwd / "token.txt").write_text(token + "\n", encoding="utf-8")
    return f'"token-file" = "{cwd / "token.txt"}"\n'


def recorded(cwd: Path, mapping: str = MAPPING, token: str | None = TOKEN) -> FakeTracker:
    """A record in cwd with a Feature, a started Story and a removed Bug, the mapping set.

    The token is written to a file in cwd that the mapping names, unless it is none. Returns the
    fake tracker the record is run with; it has created nothing yet.
    """
    tracker = FakeTracker()
    for argv in SETUP:
        run(argv, cwd, tracker)
    named = "" if token is None else token_line(cwd, token)
    (cwd / ".fgraph" / "config.toml").write_text(mapping + named, encoding="utf-8")
    return tracker
