"""The criterion of S-0319: fgraph complete closes an open Risk with no Task by its answer.

Run end to end through `run` on the files of a record in a temporary directory, with the
development off: a Risk with no Task has no commit, so none is needed with it on either.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, files_of, runs

pytestmark = pytest.mark.functional

TERM = ("add", "term", "lane", "--means", "a path of work")
RISK = ("add", "risk", "The disk may fill", "--trigger", "df shows 95%", "--impact", "writes fail")
STORY = ("add", "story", "Free the disk", "--given", "a", "--when", "b", "--then", "c")
TASK = ("add", "task", "Free it", "--parent", "S-0001", "--output", "a file")
MITIGATED = (TERM, STORY, TASK, ("start", "S-0001"), ("start", "T-0001"))
DONE = (
    ("complete", "T-0001", "--commit", "abc1234"),
    ("complete", "S-0001", "--commit", "def5678"),
)
DEPENDS = (*RISK, "--depends-on", "S-0001")
FEATURE = ("add", "feature", "A feature", "--criterion", "it holds")
MITIGATE = ("complete", "R-0001", "--decision", "d", "--answer", "mitigated")


def close(answer: str, *more: str) -> tuple[str, ...]:
    """The complete of R-0001 with its decision, the answer and what more is given."""
    return ("complete", "R-0001", "--decision", "it is kept", "--answer", answer, *more)


def refused(argv: tuple[str, ...], tmp_path: Path) -> tuple[int, str, str]:
    """The exit status of a run, its output and the last line of its error output."""
    outcome = fgraph(argv, tmp_path)
    return outcome.status, outcome.out, outcome.err.splitlines()[-1]


def marks(tmp_path: Path, *argv: str) -> list[tuple[str, str | None, str]]:
    """The ref, the mark and the text of each line fgraph knowledge lists with argv."""
    listed = json.loads(fgraph(("knowledge", "--format", "json", *argv), tmp_path).out)
    return [(each["ref"], each["mark"], each["text"]) for each in listed["lines"]]


@pytest.mark.parametrize("answer", ["resolved", "accepted"])
@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_a_risk_completed_with_an_answer_is_listed_as_completed_with_it(
    answer: str, tmp_path: Path
) -> None:
    runs(tmp_path, TERM, RISK, close(answer))
    listed = fgraph(("status",), tmp_path)
    assert (listed.out, listed.err) == (
        f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  R-0001  {answer}  The disk may fill\n",
        "",
    )


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_status_json_lists_the_completed_risk_with_its_answer_and_no_commit(
    tmp_path: Path,
) -> None:
    runs(tmp_path, TERM, RISK, close("accepted"))
    document = json.loads(fgraph(("status", "--format", "json"), tmp_path).out)
    completed = next(b["items"] for b in document["buckets"] if b["name"] == "completed")
    assert (
        [(i["id"], i["kind"], i["answer"], i["commit"], i["flow"]) for i in completed],
        document["risks"],
    ) == ([("R-0001", "risk", "accepted", None, None)], [])


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_the_board_lists_the_completed_risk_with_its_answer(tmp_path: Path) -> None:
    runs(tmp_path, TERM, RISK, close("resolved"))
    board = fgraph(("status", "--board"), tmp_path)
    assert "| R-0001  resolved  The" in board.out


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_a_completed_risk_under_a_started_feature_is_listed_once_with_its_answer(
    tmp_path: Path,
) -> None:
    runs(tmp_path, FEATURE, (*RISK, "--parent", "F-0001"), ("start", "F-0001"), close("resolved"))
    lines = fgraph(("status",), tmp_path).out.splitlines()
    assert [line.strip() for line in lines if "R-0001" in line] == [
        "R-0001  resolved  The disk may fill"
    ]


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_knowledge_lists_the_decision_of_a_resolved_risk_with_its_answer_and_no_mark(
    tmp_path: Path,
) -> None:
    runs(tmp_path, TERM, RISK, close("resolved", "--about", "lane"))
    line = fgraph(("knowledge",), tmp_path).out
    assert line == (
        "2026-01-01 UTC  decision  R-0001#1  it is kept (answer resolved)  (about lane)\n"
    )


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_the_decision_of_a_mitigated_risk_has_no_mark(tmp_path: Path) -> None:
    runs(tmp_path, *MITIGATED, *DONE, DEPENDS, MITIGATE)
    assert marks(tmp_path, "--side", "project") == [("R-0001#1", None, "d (answer mitigated)")]


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_the_decision_of_an_accepted_risk_is_a_standing_line(tmp_path: Path) -> None:
    runs(tmp_path, TERM, RISK, close("accepted"))
    assert marks(tmp_path, "--mark", "standing") == [
        ("R-0001#1", "standing", "it is kept (answer accepted)")
    ]


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_a_later_line_supersedes_the_standing_decision_of_an_accepted_risk(
    tmp_path: Path,
) -> None:
    runs(
        tmp_path,
        TERM,
        RISK,
        STORY,
        close("accepted"),
        ("note", "S-0001", "--decision", "kept no more", "--supersedes", "R-0001#1"),
    )
    assert (
        marks(tmp_path, "--mark", "standing"),
        marks(tmp_path, "--live", "--mark", "standing"),
    ) == (
        [("R-0001#1", "standing", "it is kept (answer accepted)")],
        [],
    )


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_show_lists_the_answer_and_the_decision_of_the_completed_risk(tmp_path: Path) -> None:
    runs(tmp_path, TERM, RISK, close("accepted"))
    lines = fgraph(("show", "R-0001"), tmp_path).out.splitlines()
    assert [line for line in lines if "accepted" in line] == [
        "  answer       accepted",
        "  decision  2026-01-01 UTC  R-0001#1  it is kept (answer accepted)  (standing)",
    ]


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_a_risk_with_no_task_goes_from_backlog_to_completed_with_no_started_time(
    tmp_path: Path,
) -> None:
    runs(tmp_path, TERM, RISK, close("accepted"))
    held = (tmp_path / ".fgraph" / "items" / "R-0001.toml").read_text(encoding="utf-8")
    keys = ("state", "started", "commit")
    assert [line for line in held.splitlines() if line.split(" ")[0] in keys] == [
        'state = "completed"'
    ]


@pytest.mark.xfail(strict=True, reason="S-0319: status and knowledge list it")
def test_mitigated_is_taken_once_an_item_the_risk_depends_on_is_completed(
    tmp_path: Path,
) -> None:
    runs(tmp_path, *MITIGATED, *DONE, DEPENDS, MITIGATE)
    assert "  R-0001  mitigated  The disk may fill\n" in fgraph(("status",), tmp_path).out


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_mitigated_is_taken_where_one_of_several_items_it_depends_on_is_completed(
    tmp_path: Path,
) -> None:
    waiting = ("add", "story", "Wait", "--given", "a", "--when", "b", "--then", "c")
    runs(tmp_path, *MITIGATED, *DONE, waiting, (*DEPENDS, "--depends-on", "S-0002"))
    done = fgraph(MITIGATE, tmp_path)
    assert (done.status, done.out) == (0, "completed R-0001\n")


@pytest.mark.parametrize(
    ("steps", "said"),
    [
        (
            (TERM, RISK),
            "R-0001 is completed as mitigated once an item it depends on is completed: "
            "it depends on none, amend it with --depends-on ID",
        ),
        (
            (TERM, STORY, DEPENDS),
            "R-0001 is completed as mitigated once an item it depends on is completed: "
            "S-0001 is backlog",
        ),
    ],
    ids=["depends-on-none", "depends-on-an-item-in-backlog"],
)
@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_mitigated_is_refused_naming_the_mitigation_missing_and_the_risk_stays_open(
    steps: tuple[tuple[str, ...], ...], said: str, tmp_path: Path
) -> None:
    runs(tmp_path, *steps)
    before = files_of(tmp_path / ".fgraph")
    assert (refused(MITIGATE, tmp_path), files_of(tmp_path / ".fgraph") == before) == (
        (2, "", f"fgraph: error: {said}"),
        True,
    )


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_mitigated_is_refused_where_the_only_item_it_depends_on_is_removed(
    tmp_path: Path,
) -> None:
    runs(tmp_path, TERM, STORY, DEPENDS, ("remove", "S-0001", "--reason", "no"))
    assert refused(MITIGATE, tmp_path) == (
        2,
        "",
        "fgraph: error: R-0001 is completed as mitigated once an item it depends on is completed: "
        "S-0001 is removed",
    )


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ("complete", "R-0001"),
            "R-0001 is completed with its decision: it states a trigger and an impact",
        ),
        (
            ("complete", "R-0001", "--decision", "kept"),
            "R-0001 is completed with its answer: resolved, mitigated, accepted or occurred",
        ),
        (
            ("complete", "R-0001", "--decision", "kept", "--answer", "maybe"),
            "R-0001 is completed with its answer: resolved, mitigated, accepted or occurred",
        ),
        (
            ("complete", "R-0001", "--answer", "accepted"),
            "an answer is given beside its decision",
        ),
        (
            close("accepted", "--commit", "abc1234"),
            "R-0001 is completed with no commit: a Risk with no Task has no work",
        ),
    ],
    ids=["no-decision", "no-answer", "another-word", "no-decision-with-answer", "a-commit"],
)
@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_a_complete_with_no_answer_no_decision_or_another_word_is_refused_and_the_risk_stays_open(
    argv: tuple[str, ...], said: str, tmp_path: Path
) -> None:
    runs(tmp_path, TERM, RISK)
    before = files_of(tmp_path / ".fgraph")
    assert (refused(argv, tmp_path), files_of(tmp_path / ".fgraph") == before) == (
        (2, "", f"fgraph: error: {said}"),
        True,
    )


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_occurred_is_not_taken_yet_it_warns_writes_nothing_and_exits_with_two(
    tmp_path: Path,
) -> None:
    runs(tmp_path, TERM, RISK)
    before = files_of(tmp_path / ".fgraph")
    outcome = fgraph(close("occurred"), tmp_path)
    assert (outcome, files_of(tmp_path / ".fgraph") == before) == (
        Outcome(
            2,
            "",
            "[WARN] not implemented yet: fgraph complete of a Risk with the answer occurred: "
            "nothing is done with R-0001\n",
        ),
        True,
    )


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_a_risk_that_holds_a_task_is_refused_at_complete(tmp_path: Path) -> None:
    runs(tmp_path, TERM, RISK)
    path = tmp_path / ".fgraph" / "items" / "R-0001.toml"
    held = path.read_text(encoding="utf-8")
    path.write_text(
        held + '\n[[tasks]]\nid = "T-0001"\nstate = "backlog"\ntitle = "t"\n'
        'expected_output = "o"\ncreated = 2026-01-01T00:00:00Z\n',
        encoding="utf-8",
    )
    assert refused(close("accepted"), tmp_path) == (
        2,
        "",
        "fgraph: error: R-0001 holds Tasks: only a Risk with no Task is completed from Backlog",
    )


@pytest.mark.xfail(strict=True, reason="S-0319: fgraph complete takes a Risk")
def test_verify_of_a_completed_risk_is_refused_as_that_of_a_spike(tmp_path: Path) -> None:
    runs(tmp_path, TERM, RISK, close("accepted"))
    assert refused(("verify", "R-0001", "--yes", "seen"), tmp_path) == (
        2,
        "",
        "fgraph: error: R-0001 is a Risk: fgraph verify takes a completed Story, Bug or Upkeep",
    )
