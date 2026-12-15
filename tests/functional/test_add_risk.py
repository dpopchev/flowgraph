"""The criterion of S-0317: fgraph add risk adds a Risk and fgraph show prints it.

Run end to end through `run` on the files of a record in a temporary directory.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, files_of, runs

pytestmark = pytest.mark.functional

WAITING = pytest.mark.xfail(strict=True, reason="S-0317")
TITLE = "The push of main is refused"
TRIGGER = ("--trigger", "fgraph land exits non-zero")
IMPACT = ("--impact", "main and the record disagree")
RISK = ("add", "risk", TITLE, *TRIGGER, *IMPACT)
UNDER = ("--parent", "F-0001", "--about", "lane")
STORY = ("add", "story", "A story", "--given", "a", "--when", "b", "--then", "c", "--about", "lane")
TERM = ("add", "term", "lane", "--means", "a path of work")
FEATURE = ("add", "feature", "A feature", "--criterion", "it holds")
LEFT_OUT = "[WARN] not implemented yet: fgraph {} of a Risk: R-0001 is left out\n"
NOTHING = "[WARN] not implemented yet: fgraph {} of a Risk: nothing is done with R-0001\n"
REFUSED = "fgraph: error: fgraph {} does not take a Risk yet: nothing is done with R-0001"


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a term, a Feature, a Story and a Risk under the Feature."""
    runs(tmp_path, TERM, FEATURE, STORY, (*RISK, *UNDER))
    return tmp_path


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def named(argv: Sequence[str]) -> str:
    """The command of the arguments as a message names it: an add with its kind."""
    return " ".join(argv[:2]) if argv[0] == "add" else argv[0]


@WAITING
def test_a_risk_is_added_under_the_first_id_of_its_kind(tmp_path: Path) -> None:
    assert fgraph(RISK, tmp_path) == Outcome(0, "added R-0001\n", "")


@WAITING
def test_a_risk_is_shown_with_its_trigger_and_its_impact(tmp_path: Path) -> None:
    assert runs(tmp_path, RISK, ("show", "R-0001")).out == (
        f"R-0001  {TITLE}\n"
        "  bucket       backlog\n"
        "  trigger      fgraph land exits non-zero\n"
        "  impact       main and the record disagree\n"
        "Tasks (0)\n"
    )


@WAITING
def test_the_response_given_is_shown_under_the_impact(tmp_path: Path) -> None:
    shown = runs(tmp_path, (*RISK, "--response", "watch"), ("show", "R-0001"))
    assert "  impact       main and the record disagree\n  response     watch\n" in shown.out


@WAITING
def test_the_json_of_a_risk_holds_its_kind_and_its_parts(tmp_path: Path) -> None:
    shown = runs(tmp_path, RISK, ("show", "R-0001", "--format", "json"))
    read = json.loads(shown.out)
    parts = {name: read["criterion"][name] for name in ("trigger", "impact", "response")}
    assert (read["kind"], read["bucket"], parts) == (
        "risk",
        "backlog",
        {"trigger": TRIGGER[1], "impact": IMPACT[1], "response": None},
    )


@WAITING
@pytest.mark.parametrize(
    ("given", "missing"), [(IMPACT, "--trigger"), (TRIGGER, "--impact")], ids=["trigger", "impact"]
)
def test_a_risk_with_a_part_missing_is_refused_naming_it(
    given: Sequence[str], missing: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    refused = fgraph(("add", "risk", TITLE, *given), tmp_path)
    said = capsys.readouterr().err.splitlines()[-1]
    assert (refused.status, said, files_of(tmp_path / ".fgraph")) == (
        2,
        f"fgraph add risk: error: the following arguments are required: {missing}",
        {},
    )


@WAITING
def test_the_relations_of_a_risk_are_taken_and_shown(tmp_path: Path) -> None:
    options = (*UNDER, "--complexity", "low", "--filed-during", "S-0001")
    shown = runs(tmp_path, TERM, FEATURE, STORY, (*RISK, *options), ("show", "R-0001"))
    assert shown.out.splitlines()[2:6] == [
        "  parent       F-0001",
        "  filed during S-0001",
        "  about        lane",
        "  complexity   low",
    ]


@WAITING
@pytest.mark.parametrize(
    ("option", "said"),
    [
        (("--parent", "F-0002"), "no Feature F-0002 in the record"),
        (("--about", "gate"), "no term 'gate' in the record: add it with fgraph add term"),
        (("--filed-during", "S-0002"), "no Story S-0002 in the record"),
        (("--complexity", "huge"), "--complexity 'huge' is none of low, medium, high"),
    ],
    ids=["parent", "about", "filed-during", "complexity"],
)
def test_a_relation_is_refused_as_that_of_a_story(
    option: Sequence[str], said: str, tmp_path: Path
) -> None:
    of_a_story = last_error(fgraph((*STORY[:-2], *option), tmp_path))
    of_a_risk = fgraph((*RISK, *option), tmp_path)
    refusal = (2, f"fgraph: error: {said}")
    assert (of_a_story, of_a_risk.status, of_a_risk.err.splitlines()[-1:]) == (
        refusal,
        refusal[0],
        [refusal[1]],
    )


@WAITING
@pytest.mark.parametrize("command", ["status", "context", "graph", "shortfall"])
def test_a_listing_prints_what_it_printed_before_the_risk_then_warns(
    command: str, tmp_path: Path
) -> None:
    before = runs(tmp_path, TERM, FEATURE, STORY, (command,))
    listed = runs(tmp_path, (*RISK, *UNDER), (command,))
    assert listed == Outcome(0, before.out, before.err + LEFT_OUT.format(command))


@WAITING
def test_the_json_of_a_listing_stays_a_document(held: Path) -> None:
    listed = fgraph(("status", "--format", "json"), held)
    backlog = json.loads(listed.out)["buckets"][0]
    rows = [row["id"] for row in backlog["items"]]
    assert ("R-0001" in rows, listed.err) == (False, LEFT_OUT.format("status"))


@WAITING
@pytest.mark.parametrize(
    "argv",
    [("about", "R-0001"), ("brief", "R-0001"), ("brief", "R-0001", "--format", "json")],
    ids=["about", "brief", "brief-json"],
)
def test_a_command_that_only_reads_given_the_risk_warns_alone(
    argv: Sequence[str], held: Path
) -> None:
    assert fgraph(argv, held) == Outcome(0, "", NOTHING.format(argv[0]))


@WAITING
@pytest.mark.parametrize(
    "argv",
    [
        ("amend", "R-0001", "--title", "Another"),
        ("start", "R-0001"),
        ("block", "R-0001", "--reason", "r", "--waiting-on", "w"),
        ("unblock", "R-0001"),
        ("complete", "R-0001", "--answer", "accepted", "--decision", "kept"),
        ("land", "R-0001", "--message", "m"),
        ("remove", "R-0001", "--reason", "filed twice"),
        ("note", "R-0001", "--finding", "a fact"),
        ("hand", "R-0001", "--agent", "haiku"),
        ("add", "task", "Write it", "--parent", "R-0001", "--output", "x", "--check", "false"),
        (*STORY, "--depends-on", "R-0001"),
        (*STORY, "--filed-during", "R-0001"),
    ],
    ids=lambda argv: f"{named(argv)} {argv[-2]}".replace(" ", "-"),
)
def test_a_command_that_would_change_the_risk_or_name_it_is_refused_and_writes_nothing(
    argv: Sequence[str], held: Path
) -> None:
    before = files_of(held / ".fgraph")
    refused = fgraph(argv, held)
    assert (last_error(refused), refused.out, files_of(held / ".fgraph")) == (
        (2, REFUSED.format(named(argv))),
        "",
        before,
    )


@WAITING
@pytest.mark.parametrize(
    "argv",
    [
        ("goal", "R-0001"),
        ("verify", "R-0001", "--yes", "seen"),
        ("reorder", "R-0001", "--before", "S-0001"),
        ("commit", "R-0001", "--message", "fix: it"),
    ],
    ids=lambda argv: argv[0],
)
def test_a_command_that_never_takes_a_risk_refuses_the_one_the_record_holds(
    argv: Sequence[str], held: Path
) -> None:
    before = files_of(held / ".fgraph")
    refused = fgraph(argv, held)
    shown = fgraph(("show", "R-0001"), held)
    assert (shown.status, refused.status, refused.out, files_of(held / ".fgraph")) == (
        0,
        2,
        "",
        before,
    )


@WAITING
def test_a_start_with_no_id_never_starts_the_risk(held: Path) -> None:
    runs(held, ("remove", "S-0001", "--reason", "r"))
    refused = fgraph(("start",), held)
    shown = fgraph(("show", "R-0001"), held)
    assert (last_error(refused)[0], "  bucket       backlog\n" in shown.out) == (2, True)
