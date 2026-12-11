"""The criterion of a last push refused: the checkout holds no uncommitted file of the record.

Run end to end on the fake of the port of git, whose origin takes the first push of the landing
and refuses the second, the one after the record commit that completes the work item (B-0147).
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.test_land_push_refused import DEVELOPMENT, LAND, PUSH, fgraph, ready

pytestmark = pytest.mark.functional


def refusing_second_push(repo: FakeGit) -> None:
    """Make the push of the repository refuse from its second call on."""
    push = repo.push
    calls: list[str] = []

    def second(branch: str, beside: str | None = None) -> str:
        calls.append(branch)
        repo.refusing = len(calls) > 1
        return push(branch, beside)

    repo.push = second  # type: ignore[method-assign]


def test_a_refused_last_push_leaves_no_uncommitted_file(tmp_path: Path) -> None:
    repo = ready(tmp_path, PUSH, DEVELOPMENT)
    refusing_second_push(repo)
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, repo.uncommitted(repo.checkout)) == (2, [])


def test_a_refused_last_push_ends_with_the_command_that_pushes_main(tmp_path: Path) -> None:
    repo = ready(tmp_path, PUSH, DEVELOPMENT)
    refusing_second_push(repo)
    landed = fgraph(LAND, repo.checkout, repo)
    said = "main is not pushed -- run git push origin refs/heads/main:refs/heads/main"
    assert (landed.status, landed.err.strip().endswith(said)) == (2, True)
