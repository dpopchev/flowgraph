"""The criterion of S-0339: under `delivery.approver = "developer"` a release that tags waits.

Run on the fake of the port of git with a runner of commands that only records, and the fake of the
tracker; no git process is started, nothing is installed or sent and no release is run by a shell.
"""

import re
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_bump import ADD_STORY, BUMP, fgraph, land, project, version_tags
from tests.functional.test_release_feature_close import FEATURE_CLOSE, LAND, ONE_STORY
from tests.functional.test_release_feature_close import fgraph as fgraph_closed
from tests.functional.test_release_feature_close import ready as ready_closed
from tests.functional.test_release_record_pull import KEY, release, taking_pull_requests
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

HELD = (
    "fgraph: error: fgraph release cannot tag: delivery.approver = developer, a release waits "
    "for the developer -- the developer runs it again with --approved on the command line, which "
    "no tool takes\n"
)
DEVELOPER = 'approver = "developer"\n'
FLAGS = [["--yes"], ["--patch"], ["--minor"], ["--version", "v0.2.0"]]
UNSET = pytest.mark.parametrize("approver", ["", 'approver = "agent"\n'], ids=["not-set", "agent"])
PLAN = "next v0.2.0 (minor: S-0001 is a Story); tag with --yes, --patch, --minor or --version"


def last_line(said: Outcome) -> str:
    """The refusal of the command, the last line of its error output, after the usage line."""
    return said.err.splitlines()[-1] + "\n"


def ready(tmp_path: Path, approver: str) -> FakeGit:
    """A project whose release bumps and installs, a Story landed, the approver as given."""
    repo = project(tmp_path, f'[delivery]\nbump = "{BUMP}"\n')
    land(repo, ADD_STORY)
    table = (
        f'[development]\nenabled = true\n[delivery]\nbump = "{BUMP}"\ninstall = "make install"\n'
    )
    config = repo.checkout / ".fgraph" / "config.toml"
    config.write_text(f"{table}{approver}", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: set the delivery", ".fgraph/config.toml")
    return repo


def run(repo: FakeGit, *argv: str) -> tuple[Outcome, list[str]]:
    """Run fgraph with those words on main; what it said and the commands it ran, none for real."""
    commands: list[str] = []

    def run_step(command: str, directory: Path) -> int:
        commands.append(command)
        return 0

    effects: Effects = {"run_gate": run_step}
    return fgraph(list(argv), repo.checkout, repo, **effects), commands


@pytest.mark.parametrize("flags", FLAGS)
def test_under_the_developer_a_release_that_tags_exits_2_with_the_one_line(
    tmp_path: Path, flags: list[str]
) -> None:
    said = run(ready(tmp_path, DEVELOPER), "release", *flags)[0]
    assert (said.status, said.out, last_line(said)) == (2, "", HELD)


@pytest.mark.parametrize("flags", FLAGS)
def test_under_the_developer_a_release_that_tags_makes_no_tag_and_no_commit(
    tmp_path: Path, flags: list[str]
) -> None:
    repo = ready(tmp_path, DEVELOPER)
    before = (dict(repo.heads), version_tags(repo))
    run(repo, "release", *flags)
    assert (dict(repo.heads), version_tags(repo)) == before


@pytest.mark.parametrize("flags", FLAGS)
def test_under_the_developer_a_release_that_tags_runs_no_bump_and_no_install(
    tmp_path: Path, flags: list[str]
) -> None:
    assert run(ready(tmp_path, DEVELOPER), "release", *flags)[1] == []


def test_under_the_developer_with_approved_the_release_tags(tmp_path: Path) -> None:
    repo = ready(tmp_path, DEVELOPER)
    said = run(repo, "release", "--yes", "--approved")[0]
    assert (said.status, version_tags(repo)) == (0, ["v0.1.0", "v0.2.0"])


def test_under_the_developer_with_approved_the_bump_and_the_install_run(tmp_path: Path) -> None:
    commands = run(ready(tmp_path, DEVELOPER), "release", "--yes", "--approved")[1]
    assert commands == ["printf '%s\n' 0.2.0 > VERSION", "make install"]


def test_under_the_developer_a_plain_release_prints_its_plan_and_is_not_refused(
    tmp_path: Path,
) -> None:
    repo = ready(tmp_path, DEVELOPER)
    said = run(repo, "release")[0]
    assert (said.status, said.err, version_tags(repo)) == (0, "", ["v0.1.0"])


def test_under_the_developer_the_plan_names_the_flags_with_approved(tmp_path: Path) -> None:
    said = run(ready(tmp_path, DEVELOPER), "release")[0]
    assert said.out == f"{PLAN}, each with --approved\n"


@UNSET
def test_with_the_key_not_set_or_agent_a_release_tags_with_no_flag(
    tmp_path: Path, approver: str
) -> None:
    repo = ready(tmp_path, approver)
    assert (run(repo, "release", "--yes")[0].status, version_tags(repo)) == (
        0,
        ["v0.1.0", "v0.2.0"],
    )


@UNSET
def test_with_the_key_not_set_or_agent_the_plan_is_that_of_today(
    tmp_path: Path, approver: str
) -> None:
    assert run(ready(tmp_path, approver), "release")[0].out == f"{PLAN}\n"


def test_with_the_key_not_set_the_flag_changes_nothing(tmp_path: Path) -> None:
    assert run(ready(tmp_path, ""), "release", "--yes", "--approved")[0].status == 0


@pytest.mark.parametrize("flags", FLAGS)
def test_by_pull_request_a_release_that_tags_is_refused_before_a_pull_request_is_asked(
    tmp_path: Path, flags: list[str]
) -> None:
    repo = taking_pull_requests(tmp_path, f"{KEY}{DEVELOPER}")
    tracker = FakeTracker()
    said = release(repo, tracker, *flags)
    assert (said.status, last_line(said), tracker.opened, tracker.asked) == (2, HELD, [], [])


def test_by_pull_request_the_rerun_it_prints_holds_approved(tmp_path: Path) -> None:
    repo = taking_pull_requests(tmp_path, f"{KEY}{DEVELOPER}")
    left = release(repo, FakeTracker(), "--yes", "--approved")
    printed = re.search(r"run (fgraph release [^\n]*?) again", left.out)
    assert printed is not None and printed.group(1) == "fgraph release --version v0.2.0 --approved"


def test_by_pull_request_the_rerun_read_from_the_output_and_run_tags(tmp_path: Path) -> None:
    repo = taking_pull_requests(tmp_path, f"{KEY}{DEVELOPER}")
    tracker = FakeTracker()
    left = release(repo, tracker, "--yes", "--approved")
    printed = re.search(r"run fgraph (release [^\n]*?) again", left.out)
    assert printed is not None
    tracker.merges = lambda asked: repo.merge_on_origin(asked.source, "Merge")
    again = release(repo, tracker, *printed.group(1).split()[1:])
    assert (again.status, "v0.2.0" in repo.tags) == (0, True)


def test_a_landing_that_tags_at_the_close_of_a_feature_needs_no_flag(tmp_path: Path) -> None:
    repo = ready_closed(tmp_path, f"{FEATURE_CLOSE}{DEVELOPER}", ONE_STORY)
    landed = fgraph_closed(LAND, repo.checkout, repo)
    assert (landed.status, sorted(repo.tags)) == (0, ["v0.1.0"])
