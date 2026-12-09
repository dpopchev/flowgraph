"""fgraph seed DIR: a git repository and its record, built in one run, the development as named."""

from pathlib import Path

import pytest

from tests.parser.seed_run import IDENTITY, Outcome, fgraph, git, no_identity

pytestmark = pytest.mark.edge


@pytest.fixture(autouse=True)
def bare_git(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Every test starts with no identity for git."""
    no_identity(monkeypatch, tmp_path)


class TestSeededRecord:
    """A seed of a missing directory, run with no option."""

    @pytest.fixture
    def seeded(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> tuple[Path, Outcome]:
        target = tmp_path / "seeded"
        return target, fgraph(["seed", str(target)], tmp_path, monkeypatch, capsys)

    def test_exits_with_0(self, seeded: tuple[Path, Outcome]) -> None:
        assert seeded[1].status == 0

    def test_ends_its_output_with_the_path(self, seeded: tuple[Path, Outcome]) -> None:
        assert seeded[1].out.splitlines()[-1] == str(seeded[0])

    def test_prints_one_line_per_step_before_the_path(self, seeded: tuple[Path, Outcome]) -> None:
        assert len(seeded[1].out.splitlines()) > 2

    def test_makes_a_git_repository_on_main(self, seeded: tuple[Path, Outcome]) -> None:
        assert git(seeded[0], "branch", "--show-current") == "main"

    def test_commits_the_record_under_the_throwaway_identity(
        self, seeded: tuple[Path, Outcome]
    ) -> None:
        assert (
            git(seeded[0], "log", "--format=%an <%ae>", "-1") == "fgraph seed <seed@fgraph.invalid>"
        )

    def test_leaves_the_development_on_by_default(
        self,
        seeded: tuple[Path, Outcome],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        shown = fgraph(["config", "show"], seeded[0], monkeypatch, capsys)
        assert "development.enabled = true" in shown.out

    def test_writes_nothing_beside_the_directory(
        self, seeded: tuple[Path, Outcome], tmp_path: Path
    ) -> None:
        assert sorted(path.name for path in tmp_path.iterdir()) == ["gitconfig", "seeded"]

    def test_sets_no_git_config_of_the_repository(self, seeded: tuple[Path, Outcome]) -> None:
        assert "user.name" not in (seeded[0] / ".git" / "config").read_text(encoding="utf-8")


def test_leaves_the_development_off_when_named_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "seeded"
    fgraph(["seed", str(target), "--development", "off"], tmp_path, monkeypatch, capsys)
    shown = fgraph(["config", "show"], target, monkeypatch, capsys)
    assert "development.enabled = false" in shown.out


def test_commits_under_the_identity_of_the_environment_when_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in IDENTITY:
        monkeypatch.setenv(name, "a developer" if name.endswith("NAME") else "dev@example.com")
    target = tmp_path / "seeded"
    fgraph(["seed", str(target)], tmp_path, monkeypatch, capsys)
    assert git(target, "log", "--format=%an <%ae>", "-1") == "a developer <dev@example.com>"


def test_seeds_an_empty_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "empty"
    target.mkdir()
    assert fgraph(["seed", str(target)], tmp_path, monkeypatch, capsys).status == 0


class TestRefusedDirectory:
    """A directory that holds something: exit 2, and it is left as it was."""

    @pytest.fixture
    def refused(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> tuple[Path, Outcome]:
        target = tmp_path / "held"
        target.mkdir()
        (target / "keep.txt").write_text("kept\n", encoding="utf-8")
        return target, fgraph(["seed", str(target)], tmp_path, monkeypatch, capsys)

    def test_exits_with_2(self, refused: tuple[Path, Outcome]) -> None:
        assert refused[1].status == 2

    def test_names_the_directory_that_is_not_empty(self, refused: tuple[Path, Outcome]) -> None:
        assert f"{refused[0]} is not empty" in refused[1].err

    def test_leaves_the_directory_as_it_was(self, refused: tuple[Path, Outcome]) -> None:
        assert [path.name for path in refused[0].iterdir()] == ["keep.txt"]


class TestMissingParent:
    """A directory whose parent is missing: exit 2, nothing written."""

    @pytest.fixture
    def refused(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> tuple[Path, Outcome]:
        target = tmp_path / "absent" / "seeded"
        return target, fgraph(["seed", str(target)], tmp_path, monkeypatch, capsys)

    def test_exits_with_2(self, refused: tuple[Path, Outcome]) -> None:
        assert refused[1].status == 2

    def test_writes_nothing(self, refused: tuple[Path, Outcome], tmp_path: Path) -> None:
        assert sorted(path.name for path in tmp_path.iterdir()) == ["gitconfig"]
