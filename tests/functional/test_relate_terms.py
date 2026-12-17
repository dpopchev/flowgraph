"""The criterion of S-0071: two terms related with part-of are shown, each side by its name.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


class TestTwoTermsRelatedWithPartOf:
    @pytest.fixture
    def related(self, tmp_path: Path) -> Outcome:
        fgraph(["add", "term", "gate", "--means", "a check before a landing"], tmp_path)
        fgraph(["add", "term", "lane", "--means", "one work item in its own worktree"], tmp_path)
        return fgraph(["relate", "gate", "part-of", "lane"], tmp_path)

    def test_relate_exits_with_zero(self, related: Outcome) -> None:
        assert related.status == 0

    def test_show_of_the_first_lists_that_it_is_part_of_the_second(
        self, related: Outcome, tmp_path: Path
    ) -> None:
        assert "  part of  lane\n" in fgraph(["show", "gate"], tmp_path).out

    def test_show_of_the_second_lists_the_first_as_its_part(
        self, related: Outcome, tmp_path: Path
    ) -> None:
        assert "  parts  gate\n" in fgraph(["show", "lane"], tmp_path).out


@pytest.fixture
def terms(tmp_path: Path) -> Path:
    """A record with the terms gate and lane."""
    fgraph(["add", "term", "gate", "--means", "a check before a landing"], tmp_path)
    fgraph(["add", "term", "lane", "--means", "one work item in its own worktree"], tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ["relate", "gate", "owns", "lane"],
            "'owns' is no kind of relation: is-a, part-of or a term of the category relation, "
            "declared with fgraph add term owns --means TEXT, then fgraph amend owns "
            "--category relation",
        ),
        (["relate", "gate", "part-of", "none"], "no term 'none' in the record"),
        (["relate", "gate", "part-of", "gate"], "gate cannot be part-of itself"),
    ],
    ids=["a-kind-outside-the-set", "a-term-not-in-the-record", "itself"],
)
def test_a_relation_refused_exits_with_two_and_says_why(
    argv: list[str], said: str, terms: Path
) -> None:
    refused = fgraph(argv, terms)
    assert (refused.status, refused.err.splitlines()[-1]) == (2, f"fgraph: error: {said}")


def test_a_relation_kept_already_exits_with_two_and_writes_nothing(terms: Path) -> None:
    fgraph(["relate", "gate", "part-of", "lane"], terms)
    kept = (terms / ".fgraph" / "terms" / "gate.toml").read_text(encoding="utf-8")
    again = fgraph(["relate", "gate", "part-of", "lane"], terms)
    now = (terms / ".fgraph" / "terms" / "gate.toml").read_text(encoding="utf-8")
    assert (again.status, now) == (2, kept)


def test_a_relation_that_closes_a_cycle_exits_with_two_and_writes_nothing(terms: Path) -> None:
    fgraph(["relate", "gate", "part-of", "lane"], terms)
    refused = fgraph(["relate", "lane", "part-of", "gate"], terms)
    assert (
        refused.status,
        "part_of" in (terms / ".fgraph" / "terms" / "lane.toml").read_text(),
    ) == (
        2,
        False,
    )


class TestARelationTakenBack:
    @pytest.fixture
    def taken(self, terms: Path) -> Outcome:
        fgraph(["relate", "gate", "is-a", "lane"], terms)
        return fgraph(["relate", "gate", "is-a", "lane", "--remove"], terms)

    def test_exits_with_zero_and_says_it(self, taken: Outcome) -> None:
        assert (taken.status, taken.out) == (0, "unrelated gate is-a lane\n")

    def test_show_lists_the_relation_no_more_and_both_terms_stand(
        self, taken: Outcome, terms: Path
    ) -> None:
        shown = (fgraph(["show", "gate"], terms), fgraph(["show", "lane"], terms))
        assert (
            "is a" in shown[0].out or "kinds" in shown[1].out,
            shown[0].status,
            shown[1].status,
        ) == (False, 0, 0)


def test_a_relation_not_held_taken_back_exits_with_two_and_writes_nothing(terms: Path) -> None:
    kept = (terms / ".fgraph" / "terms" / "gate.toml").read_text(encoding="utf-8")
    refused = fgraph(["relate", "gate", "is-a", "lane", "--remove"], terms)
    now = (terms / ".fgraph" / "terms" / "gate.toml").read_text(encoding="utf-8")
    assert (refused.status, refused.err.splitlines()[-1], now) == (
        2,
        "fgraph: error: gate is not is-a lane",
        kept,
    )
