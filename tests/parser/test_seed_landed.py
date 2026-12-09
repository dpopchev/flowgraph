"""fgraph seed DIR --landed N: N Stories worked in trunk mode, completed and verified."""

import contextlib
import io
import sys
from pathlib import Path

import pytest

from flowgraph.entry import main
from tests.parser.seed_run import Outcome, git, no_identity

pytestmark = pytest.mark.edge


def ran(argv: list[str], cwd: Path) -> Outcome:
    """Run `fgraph` with the arguments in cwd through entry.main, and take what it wrote."""
    out, err = io.StringIO(), io.StringIO()
    status = 0
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        patch.chdir(cwd)
        patch.setattr(sys, "argv", ["fgraph", *argv])
        try:
            main()
        except SystemExit as ended:
            status = ended.code if isinstance(ended.code, int) else 2
    return Outcome(status, out.getvalue(), err.getvalue())


def seeded_in(tmp_path_factory: pytest.TempPathFactory, *options: str) -> tuple[Path, Outcome]:
    """Seed a new directory under a fresh root with git left no identity; where and what it said."""
    root = tmp_path_factory.mktemp("seed")
    with pytest.MonkeyPatch.context() as patch:
        no_identity(patch, root)
        target = root / "seeded"
        return target, ran(["seed", str(target), *options], root)


class TestTwoLanded:
    """A seed with two landed Stories, the development on."""

    @pytest.fixture(scope="class")
    @classmethod
    def seeded(cls, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
        return seeded_in(tmp_path_factory, "--landed", "2")

    def test_exits_with_0(self, seeded: tuple[Path, Outcome]) -> None:
        assert seeded[1].status == 0

    def test_ends_its_output_with_the_path(self, seeded: tuple[Path, Outcome]) -> None:
        assert seeded[1].out.splitlines()[-1] == str(seeded[0])

    def test_lists_two_stories_completed(self, seeded: tuple[Path, Outcome]) -> None:
        assert "Completed (2)" in ran(["status"], seeded[0]).out

    def test_reads_the_first_story_verified_yes(self, seeded: tuple[Path, Outcome]) -> None:
        assert "verified yes" in ran(["show", "S-0001"], seeded[0]).out

    def test_reads_the_second_story_verified_yes(self, seeded: tuple[Path, Outcome]) -> None:
        assert "verified yes" in ran(["show", "S-0002"], seeded[0]).out

    def test_commits_the_file_of_each_story_in_the_repository(
        self, seeded: tuple[Path, Outcome]
    ) -> None:
        assert git(seeded[0], "ls-files", "seed-1.txt", "seed-2.txt").splitlines() == [
            "seed-1.txt",
            "seed-2.txt",
        ]

    def test_leaves_the_repository_clean(self, seeded: tuple[Path, Outcome]) -> None:
        assert git(seeded[0], "status", "--porcelain") == ""

    def test_leaves_the_mode_at_its_default(self, seeded: tuple[Path, Outcome]) -> None:
        assert 'development.mode = "branch"' in ran(["config", "show"], seeded[0]).out

    def test_leaves_the_development_on(self, seeded: tuple[Path, Outcome]) -> None:
        assert "development.enabled = true" in ran(["config", "show"], seeded[0]).out

    def test_writes_nothing_beside_the_directory(self, seeded: tuple[Path, Outcome]) -> None:
        assert sorted(path.name for path in seeded[0].parent.iterdir()) == ["gitconfig", "seeded"]


def test_leaves_the_development_off_when_named_off(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    target, _ = seeded_in(tmp_path_factory, "--landed", "1", "--development", "off")
    assert "development.enabled = false" in ran(["config", "show"], target).out


def test_lists_no_completed_story_when_none_is_landed(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    target, _ = seeded_in(tmp_path_factory)
    assert "Completed (0)" in ran(["status"], target).out
