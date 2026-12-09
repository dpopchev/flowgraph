"""fgraph seed DIR --finding ID=TEXT: an open finding on each named landed Story."""

from pathlib import Path

import pytest

from tests.parser.seed_run import Outcome, git
from tests.parser.test_seed_landed import ran, seeded_in

pytestmark = pytest.mark.edge

FINDINGS = ("--finding", "S-0001=first finding", "--finding", "S-0002=a = b holds")


class TestTwoFindings:
    """A seed of two landed Stories, a finding on each."""

    @pytest.fixture(scope="class")
    @classmethod
    def seeded(cls, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
        return seeded_in(tmp_path_factory, "--landed", "2", *FINDINGS)

    def test_exits_with_0(self, seeded: tuple[Path, Outcome]) -> None:
        assert seeded[1].status == 0

    def test_lists_the_first_finding_open_on_its_item(self, seeded: tuple[Path, Outcome]) -> None:
        lines = ran(["knowledge", "--mark", "open"], seeded[0]).out.splitlines()
        assert [line for line in lines if "first finding" in line and "S-0001" in line] != []

    def test_lists_the_second_finding_whole_though_it_holds_an_equal_sign(
        self, seeded: tuple[Path, Outcome]
    ) -> None:
        lines = ran(["knowledge", "--mark", "open"], seeded[0]).out.splitlines()
        assert [line for line in lines if "a = b holds" in line and "S-0002" in line] != []

    def test_notes_the_findings_after_the_landings(self, seeded: tuple[Path, Outcome]) -> None:
        subjects = git(seeded[0], "log", "--format=%s", "-2").splitlines()
        assert [subject for subject in subjects if "note" not in subject] == []

    def test_still_lists_the_stories_completed(self, seeded: tuple[Path, Outcome]) -> None:
        assert "Completed (2)" in ran(["status"], seeded[0]).out


class TestFindingOnAnItemNotLanded:
    """A finding on an id the seed does not land: exit 2, and nothing is written."""

    @pytest.fixture(scope="class")
    @classmethod
    def refused(cls, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
        return seeded_in(tmp_path_factory, "--landed", "1", "--finding", "S-0002=missing")

    def test_exits_with_2(self, refused: tuple[Path, Outcome]) -> None:
        assert refused[1].status == 2

    def test_names_the_id_that_is_not_a_landed_story(self, refused: tuple[Path, Outcome]) -> None:
        assert "S-0002 is not a landed Story" in refused[1].err

    def test_writes_nothing(self, refused: tuple[Path, Outcome]) -> None:
        assert not refused[0].exists()


def test_refuses_a_finding_with_no_item_and_no_equal_sign(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    _, done = seeded_in(tmp_path_factory, "--landed", "1", "--finding", "no item")
    assert done.status == 2
