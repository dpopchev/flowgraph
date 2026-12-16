"""The criterion of S-0327, beside the close: it starts no other item (B-0201) and it is taken with
the development off, as with it on. Run on the fake of the port of git and on a record in a
temporary directory."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph as run_plain
from tests.functional.command import runs
from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import fgraph, plan, task

pytestmark = pytest.mark.functional

RECORD = pytest.mark.xfail(strict=True, reason="S-0327: the close is not written in the record yet")
CLOSE = ["complete", "R-0001", "--decision", "gone", "--answer", "resolved"]
STORY = ["add", "story", "Second", "--given", "g", "--when", "w", "--then", "t"]
SECOND = [*STORY, "--complexity", "low", "--parent", "F-0001"]


@RECORD
def test_the_close_of_a_started_risk_under_a_started_feature_starts_no_other_item(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    main = plan(repo)
    fgraph(["add", "feature", "A feature", "--criterion", "it holds"], main, repo)
    fgraph([*SECOND, "--realizes", "1"], main, repo)
    fgraph(task("S-0001", "Write the lock", "lock.txt"), main, repo)
    fgraph(SECOND, main, repo)
    fgraph(task("S-0002", "Write the seal", "seal.txt"), main, repo)
    fgraph(["amend", "R-0001", "--parent", "F-0001"], main, repo)
    fgraph(["start", "R-0001"], main, repo)
    fgraph(["start", "F-0001"], main, repo)
    closed = fgraph(CLOSE, main, repo)
    started = sorted(name for name in repo.heads if name.startswith("wi/S-"))
    assert (closed.status, closed.out.splitlines()[0], started) == (
        0,
        "completed R-0001",
        ["wi/S-0001-second"],
    )


@RECORD
def test_a_started_risk_is_closed_with_the_development_off_its_tasks_read_on_main(
    tmp_path: Path,
) -> None:
    add = ["add", "task", "Write the key", "--parent", "R-0001", "--output", "key.txt"]
    risk = ["add", "risk", "The cache goes stale", "--trigger", "t", "--impact", "i"]
    runs(tmp_path, risk, add, ["start", "R-0001"], ["start", "T-0001"], ["complete", "T-0001"])
    runs(tmp_path, ["add", "task", "Write the lock", *add[3:5], "--output", "lock.txt"])
    closed = run_plain(CLOSE, tmp_path)
    shown = run_plain(["show", "R-0001"], tmp_path).out
    assert (closed.status, closed.out, shown.count("bucket           removed")) == (
        0,
        "completed R-0001\n",
        1,
    )
