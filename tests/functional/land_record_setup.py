"""The setup the tests of a landing on a main that takes pull requests alone share.

The commands run on the fake of the port of git, tests/functional/fake_git.py, and the fake of
the port of the tracker, tests/tracker/pushed.py; no socket is opened and no token is read.
"""

from pathlib import Path

from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import under_agent
from tests.tracker.landing import pushed
from tests.tracker.pushed import FakeTracker

TAKES_PULL_REQUESTS = '[delivery]\npush = true\nmain = "pull-request"\n'
RECORD = "fgraph/record"
PULLS = "https://dev.azure.com/org/Proj/_git/project/pullrequest"


def merging(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges each pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge"))


def taking_pull_requests(checkout: Path, repo: FakeGit, delivery: str) -> None:
    """Commit that delivery table to the configuration of the checkout, main pushed with it, and
    have the remote refuse every later push of main."""
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8") + delivery, encoding="utf-8")
    repo.commit_all(checkout, "chore: main takes pull requests alone", ".fgraph/config.toml")
    repo.track("main")
    repo.refused_pushes.add("main")


def takes_pull_requests(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker, delivery: str = TAKES_PULL_REQUESTS
) -> Path:
    """The checkout of main with a started Story S-0001 ready to land under the agent, main
    taking pull requests alone and every push of it refused by the remote."""
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    taking_pull_requests(checkout, repo, delivery)
    return checkout


def carried(count: int, number: int, merge: str) -> str:
    """The line of the carry of that many commits by the pull request of that number."""
    commits = "1 commit" if count == 1 else f"{count} commits"
    by = f"by its record-pull-request {PULLS}/{number} at {merge}"
    return f"carried {commits} of the record to main {by}\n"
