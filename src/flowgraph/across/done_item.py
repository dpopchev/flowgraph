"""The steps of done of a completed work item, read from the record, git and the configuration.

The shell of fgraph show: it reads the facts of the work item and hands them to the pure
`done_steps` (flowgraph.status.done). It writes nothing and calls no network: pushed is the
answer of the last fetch or push. With no git work tree every step read from git is no.
"""

from collections.abc import Callable
from pathlib import Path

from flowgraph.criterion import Reply
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import OpenGit, WorkTree
from flowgraph.development.git import GitError
from flowgraph.development.release import RELEASE_TAGS
from flowgraph.development.version import VersionError, make_version
from flowgraph.feature import DONE
from flowgraph.record import Config, Gated, InstallAt, InstalledBy, Mode
from flowgraph.status.done import DoneFacts, DoneStep, done_steps
from flowgraph.task import StateName
from flowgraph.work_item import WorkItemDetail

# The steps of done of a work item, or None where it shows none.
DoneOf = Callable[[WorkItemDetail], list[DoneStep] | None]

# The install a release ran, by its tag; None when it kept none.
FindInstall = Callable[[str], str | None]

INSTALLED = "installed: "
SPIKE = "Q-"
RISK_PREFIX = "R-"


def no_done(detail: WorkItemDetail) -> None:
    """The `done_of` of a show built without it: no steps of done are listed."""
    return None


def _held(holds: Callable[[], bool | None]) -> bool:
    """True when git says the commit is held; False for no answer and for a refusal of git."""
    try:
        return holds() is True
    except GitError:
        return False


def _first_tag(work_tree: WorkTree, commit: str) -> str | None:
    """The lowest v* tag that holds the commit; None when none does."""
    steps = work_tree.release
    versions = []
    for tag in steps.find_tags(RELEASE_TAGS):
        try:
            versions.append((make_version(tag), tag))
        except VersionError:
            continue
    for _, tag in sorted(versions):
        if _held(lambda tag=tag: steps.holds_commit(tag, commit)):
            return tag
    return None


def _on_remote(work_tree: WorkTree, commit: str) -> bool:
    """True when the ref main tracks holds the commit, as the last fetch or push left it."""
    ref = work_tree.tracking_ref(MAIN)
    return ref is not None and _held(lambda: work_tree.holds_in(ref, commit))


def _from_git(work_tree: WorkTree | None, commit: str) -> tuple[bool, str | None, bool]:
    """Whether main holds the commit, the first tag that does, and whether the remote does."""
    if work_tree is None or commit == "":
        return False, None, False
    on_main = _held(lambda: work_tree.holds_in(f"refs/heads/{MAIN}", commit))
    return on_main, _first_tag(work_tree, commit), _on_remote(work_tree, commit)


def _facts(
    detail: WorkItemDetail, config: Config, work_tree: WorkTree | None, releases: FindInstall
) -> DoneFacts:
    """The facts of the work item: the record's, the configuration's, then what git says.

    The install is noted by the progress line of a landing, which counts only where a landing
    installs (`delivery.install_at`), or by the file of the first tag that holds the commit.
    """
    gate = config.development.gate
    lands = config.delivery.install_at is InstallAt.LANDING_AND_RELEASE
    noted = lands and any(
        line.task == "" and line.text.startswith(INSTALLED) for line in detail.progress
    )
    on_main, tag, on_remote = _from_git(work_tree, detail.commit)
    return DoneFacts(
        commit=detail.commit,
        on_main=on_main,
        tasks_completed=sum(task.state == StateName.COMPLETED for task in detail.tasks),
        tasks_open=sum(task.state not in DONE for task in detail.tasks),
        verified=detail.verified is not None and detail.verified.answer == Reply.YES,
        takes_answer=not detail.id.startswith((SPIKE, RISK_PREFIX)),
        gate=gate.command if isinstance(gate, Gated) else "",
        branch_mode=config.development.mode is Mode.BRANCH,
        tag=tag,
        push_on=config.delivery.push,
        on_remote=on_remote,
        install_on=isinstance(config.delivery.install, InstalledBy),
        install_noted=noted or (tag is not None and releases(tag) is not None),
    )


def _finds_no_install(tag: str) -> None:
    """The releases of a done_of built without them: no release kept an install."""
    return None


def done_of(
    config: Config, open_git: OpenGit, record: Path, releases: FindInstall = _finds_no_install
) -> DoneOf:
    """The steps of done of a work item read from the configuration, git and its own record.

    `releases` finds the install a release kept, by its tag; the default finds none. A Risk
    completed with no commit has no work to merge, test, tag or install, so it has no steps.
    """

    def of(detail: WorkItemDetail) -> list[DoneStep] | None:
        if detail.id.startswith(RISK_PREFIX) and detail.commit == "":
            return None
        return done_steps(_facts(detail, config, open_git(record), releases))

    return of
