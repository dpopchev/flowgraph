"""The criterion of S-0322: the Risks under a Feature, listed by show and no part of its work.

Run end to end through `run` on the fake of the port of git (see tests/functional/risk_setup.py).
A Risk under a Feature is no work item of it: it counts in no number of the Feature, and the
Feature completes with its last work item while the Risk is open, started or blocked. Each test
that fails on main is marked xfail, strict, and names S-0322.
"""

import json
from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import ON, fgraph, runs, task, worktree_of

pytestmark = pytest.mark.functional

CRITERION = ["--given", "g", "--when", "w", "--then", "t", "--complexity", "low"]
FEATURE = ["add", "feature", "A feature", "--criterion", "it holds"]
STORY = ["add", "story", "A story", *CRITERION, "--parent", "F-0001", "--realizes", "1"]
RISK = ["add", "risk", "The cache goes stale", "--trigger", "a stale read", "--impact", "wrong"]
SECOND = ["add", "risk", "The key leaks", "--trigger", "a log line", "--impact", "exposed"]
STORY_TREE = "S-0001-a-story"
RISK_TREE = "R-0001-the-cache-goes-stale"
LAND_STORY = ["land", "S-0001", "--message", "feat: a"]
UNDER = ["--parent", "F-0001", "--complexity", "low"]
STARTED_MAIN = (
    "F-0001  A feature\n  bucket       in-progress\nCriteria (1), met 0 of 1\n"
    "  1  not met  it holds  S-0001\nWork items (1)\n  S-0001  A story  in-progress\n"
)
FIRST_LINE = "  R-0001  The cache goes stale  "
SECOND_LINE = "  R-0002  The key leaks  "
OPEN_BLOCK = f"Risks (2)\n{FIRST_LINE}backlog\n{SECOND_LINE}backlog\n"
XFAIL = "S-0322: fgraph show of a Feature lists its open Risks"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def planned(repo: FakeGit) -> Path:
    """Main with F-0001 started with S-0001, and R-0001 with a Task, R-0002 with none, under it."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    runs(
        repo.checkout,
        repo,
        FEATURE,
        STORY,
        task("S-0001", "A task", "a.txt"),
        [*RISK, *UNDER],
        task("R-0001", "Write the key", "key.txt"),
        [*SECOND, *UNDER],
        ["start", "F-0001"],
    )
    return repo.checkout


def land_story(checkout: Path, repo: FakeGit) -> str:
    """The landing of S-0001, its Task done in its worktree; the output of the landing."""
    worktree = worktree_of(checkout, STORY_TREE)
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "a.txt").write_text("a\n", encoding="utf-8")
    repo.commit_all(worktree, "feat: a", "a.txt")
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    return fgraph(LAND_STORY, checkout, repo).out


def start_risk(checkout: Path, repo: FakeGit) -> Path:
    """R-0001 started; its worktree."""
    fgraph(["start", "R-0001"], checkout, repo)
    return worktree_of(checkout, RISK_TREE)


def block_risk(checkout: Path, repo: FakeGit) -> None:
    """R-0001 started, then blocked."""
    worktree = start_risk(checkout, repo)
    fgraph(["block", "R-0001", "--reason", "r", "--waiting-on", "x"], worktree, repo)


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_show_of_a_feature_lists_its_open_risks_apart_from_its_work_items(
    planned: Path, repo: FakeGit
) -> None:
    shown = fgraph(["show", "F-0001"], planned, repo)
    assert (shown.status, shown.out, shown.err) == (0, STARTED_MAIN + OPEN_BLOCK, "")


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_show_json_of_a_feature_holds_its_open_risks_under_risks(
    planned: Path, repo: FakeGit
) -> None:
    document = json.loads(fgraph(["show", "F-0001", "--format", "json"], planned, repo).out)
    assert (document["risks"], [item["id"] for item in document["work_items"]]) == (
        [
            {"bucket": "backlog", "id": "R-0001", "title": "The cache goes stale"},
            {"bucket": "backlog", "id": "R-0002", "title": "The key leaks"},
        ],
        ["S-0001"],
    )


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_show_json_of_a_feature_with_no_risk_holds_risks_as_an_empty_list(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    runs(repo.checkout, repo, FEATURE, STORY)
    document = json.loads(fgraph(["show", "F-0001", "--format", "json"], repo.checkout, repo).out)
    assert document.get("risks") == []


def test_show_of_a_feature_with_no_risk_has_no_block_and_no_warning(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    runs(repo.checkout, repo, FEATURE, STORY)
    text = fgraph(["show", "F-0001"], repo.checkout, repo)
    assert ("Risks" in text.out, text.err) == (False, "")


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_a_risk_completed_is_listed_in_no_block_and_no_warning_is_printed(
    planned: Path, repo: FakeGit
) -> None:
    runs(planned, repo, ["complete", "R-0002", "--answer", "resolved", "--decision", "gone"])
    shown = fgraph(["show", "F-0001"], planned, repo)
    assert (shown.out, shown.err) == (STARTED_MAIN + f"Risks (1)\n{FIRST_LINE}backlog\n", "")


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_a_started_risk_is_listed_with_its_bucket_and_no_warning_is_printed(
    planned: Path, repo: FakeGit
) -> None:
    start_risk(planned, repo)
    shown = fgraph(["show", "F-0001"], planned, repo)
    assert (shown.out, shown.err) == (
        STARTED_MAIN + f"Risks (2)\n{FIRST_LINE}in-progress\n{SECOND_LINE}backlog\n",
        "",
    )


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_a_blocked_risk_is_listed_in_in_progress_as_a_blocked_work_item_is(
    planned: Path, repo: FakeGit
) -> None:
    block_risk(planned, repo)
    shown = fgraph(["show", "F-0001"], planned, repo)
    assert (shown.out, shown.err) == (
        STARTED_MAIN + f"Risks (2)\n{FIRST_LINE}in-progress\n{SECOND_LINE}backlog\n",
        "",
    )


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_show_json_of_a_feature_lists_a_started_risk_in_its_bucket(
    planned: Path, repo: FakeGit
) -> None:
    start_risk(planned, repo)
    document = json.loads(fgraph(["show", "F-0001", "--format", "json"], planned, repo).out)
    assert [(risk["id"], risk["bucket"]) for risk in document["risks"]] == [
        ("R-0001", "in-progress"),
        ("R-0002", "backlog"),
    ]


def test_show_of_a_work_item_still_warns_of_a_risk_filed_during_it(
    planned: Path, repo: FakeGit
) -> None:
    runs(planned, repo, [*SECOND, "--filed-during", "S-0001"])
    shown = fgraph(["show", "S-0001"], planned, repo)
    assert shown.err == "[WARN] not implemented yet: fgraph show of a Risk: R-0003 is left out\n"


def test_about_of_a_feature_still_warns_of_its_risks_for_s_0325(
    planned: Path, repo: FakeGit
) -> None:
    listed = fgraph(["about", "F-0001"], planned, repo)
    assert listed.err == (
        "[WARN] not implemented yet: fgraph about of a Risk: R-0001, R-0002 are left out\n"
    )


def test_a_risk_counts_in_none_of_the_numbers_of_its_feature_started_or_landed(
    planned: Path, repo: FakeGit
) -> None:
    worktree = start_risk(planned, repo)
    started = fgraph(["status"], planned, repo).out
    fgraph(["start", "T-0002"], worktree, repo)
    (worktree / "key.txt").write_text("k\n", encoding="utf-8")
    repo.commit_all(worktree, "feat: key", "key.txt")
    fgraph(["complete", "T-0002", "--commit", repo.head(worktree).sha], worktree, repo)
    fgraph(
        ["land", "R-0001", "--answer", "mitigated", "--decision", "k", "--message", "x"],
        planned,
        repo,
    )
    landed = fgraph(["status"], planned, repo).out
    shown = fgraph(["show", "F-0001"], planned, repo).out
    assert (
        "  F-0001  0/1 W  A feature\n" in started,
        "  F-0001  0/1 W  A feature\n" in landed,
        "met 0 of 1" in shown,
    ) == (True, True, True)


def test_status_lists_a_risk_under_a_feature_in_its_place_open_started_and_completed(
    planned: Path, repo: FakeGit
) -> None:
    runs(planned, repo, ["complete", "R-0002", "--answer", "resolved", "--decision", "gone"])
    start_risk(planned, repo)
    listed = fgraph(["status"], planned, repo).out
    assert (
        "  R-0001  0/1 T  The cache goes stale\n" in listed,
        "  R-0002  " in listed.split("Completed")[1],
        "    R-000" in listed,
    ) == (True, True, False)


def test_the_block_risks_of_status_lists_the_backlog_alone_with_no_bucket(
    planned: Path, repo: FakeGit
) -> None:
    start_risk(planned, repo)
    listed = fgraph(["status"], planned, repo).out
    assert ("Risks (1)\n  R-0002  The key leaks\n" in listed, "R-0002  The key leaks  " in listed) == (
        True,
        False,
    )


@pytest.mark.parametrize("state", ["open", "started", "blocked"])
def test_the_feature_completes_with_its_last_work_item_and_the_risk_stays_under_it(
    planned: Path, repo: FakeGit, state: str
) -> None:
    worktree = start_risk(planned, repo) if state != "open" else planned
    if state == "blocked":
        fgraph(["block", "R-0001", "--reason", "r", "--waiting-on", "x"], worktree, repo)
    landing = land_story(planned, repo)
    risk = fgraph(["show", "R-0001"], planned, repo).out
    assert (
        landing.endswith("completed F-0001\n") or "completed F-0001 at" in landing,
        "  parent       F-0001\n" in risk,
        f"  bucket       {'backlog' if state == 'open' else 'in-progress'}" in risk,
    ) == (True, True, True)


def test_the_remove_of_the_last_work_item_leaves_the_feature_started_and_the_risk_open(
    planned: Path, repo: FakeGit
) -> None:
    runs(planned, repo, ["remove", "S-0001", "--reason", "not needed"])
    shown = fgraph(["show", "F-0001"], planned, repo).out
    risk = fgraph(["show", "R-0001"], planned, repo).out
    assert (
        shown.startswith("F-0001  A feature\n  bucket       in-progress\n"),
        "backlog" in risk,
    ) == (
        True,
        True,
    )


def test_add_risk_with_realizes_exits_2_and_writes_nothing(planned: Path, repo: FakeGit) -> None:
    before = sorted(path.name for path in (planned / ".fgraph" / "items").iterdir())
    refused = fgraph([*RISK, "--realizes", "1"], planned, repo)
    after = sorted(path.name for path in (planned / ".fgraph" / "items").iterdir())
    assert (refused.status, refused.out, before == after) == (2, "", True)


def test_amend_of_a_risk_with_realizes_exits_2_naming_why_and_writes_nothing(
    planned: Path, repo: FakeGit
) -> None:
    before = (planned / ".fgraph" / "items" / "R-0001.toml").read_text(encoding="utf-8")
    refused = fgraph(["amend", "R-0001", "--realizes", "1"], planned, repo)
    after = (planned / ".fgraph" / "items" / "R-0001.toml").read_text(encoding="utf-8")
    assert (refused.status, refused.err.splitlines()[-1], before == after) == (
        2,
        "fgraph: error: R-0001 has no realizes: a Risk realizes no criterion",
        True,
    )


@pytest.mark.xfail(strict=True, reason=XFAIL)
def test_a_risk_removed_is_listed_in_no_block_and_no_warning_is_printed(
    planned: Path, repo: FakeGit
) -> None:
    runs(planned, repo, ["remove", "R-0002", "--reason", "it cannot happen"])
    shown = fgraph(["show", "F-0001"], planned, repo)
    assert (shown.out, shown.err) == (STARTED_MAIN + f"Risks (1)\n{FIRST_LINE}backlog\n", "")
