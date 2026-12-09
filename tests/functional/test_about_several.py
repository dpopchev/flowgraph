"""The criterion of S-0226: fgraph about ID... --through lists the lines of several paths and terms.

Run end to end through `run` on a record in a temporary directory, where src/gate.py exists and
src/new.py does not.
"""

import json
import subprocess
from pathlib import Path
from textwrap import indent
from typing import Any

import pytest

from flowgraph.cli import open_git
from tests.functional.command import Outcome, fgraph, fgraph_on_git

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a path of work at one time"],
    ["add", "term", "other", "--means", "a word nothing here is about"],
    ["relate", "gate", "part-of", "lane"],
    ["add", "story", "the first title", *CRITERION],
    [
        *("note", "S-0001", "--decision", "the sources hold no state"),
        *("--governs", "src", "--mark", "standing"),
    ],
    [
        *("note", "S-0001", "--decision", "the gate holds no state"),
        *("--governs", "src/gate.py", "--about", "gate", "--mark", "standing"),
    ],
    [
        *("note", "S-0001", "--finding", "the gate may hold a lock"),
        *("--governs", "src/gate.py", "--about", "gate", "--mark", "open"),
    ],
    [
        *("note", "S-0001", "--decision", "the docs hold the words"),
        *("--about", "other", "--mark", "standing"),
    ],
)
# The lines of no mark: one about gate, part of lane, and one that governs src/gate.py.
UNMARKED = (
    ["note", "S-0001", "--decision", "the gate was slow", "--about", "gate"],
    [
        *("note", "S-0001", "--finding", "the gate was read"),
        *("--governs", "src/gate.py", "--about", "other"),
    ],
)
THROUGH = ["about", "--through"]
IDS = ["src/gate.py", "lane", "src/new.py"]
TEXT = (
    "Governed by\n"
    "  2026-01-01 UTC  decision  S-0001#2  the gate holds no state"
    "  (standing)  (about gate)  (governs src/gate.py)\n"
    "  2026-01-01 UTC  decision  S-0001#1  the sources hold no state  (standing)  (governs src)\n"
    "Terms\n"
    "  gate  a check before a landing  (S-0001#2 about gate)\n"
    "  lane  a path of work at one time  (gate part of lane)\n"
    "Not in the repository\n"
    "  src/new.py\n"
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose lines govern src and src/gate.py and are about gate, part of lane."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "gate.py").write_text("gate\n", encoding="utf-8")
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


@pytest.fixture
def unmarked(record: Path) -> Path:
    """The record with the lines of no mark noted after its own."""
    for argv in UNMARKED:
        assert fgraph(argv, record).status == 0
    return record


def last_error_line(outcome: Outcome) -> str:
    """The last line the run wrote to its error output."""
    return outcome.err.strip().splitlines()[-1]


def as_json(record: Path, *ids: str) -> dict[str, Any]:
    """The document `fgraph about ID... --through --format json` prints."""
    return json.loads(fgraph([*THROUGH, "--format", "json", *ids], record).out)


def refs(record: Path, *ids: str) -> list[str]:
    """The refs of the lines the JSON for the ids lists, in order."""
    return [part["ref"] for part in as_json(record, *ids)["governed_by"]]


def test_the_text_lists_the_lines_the_terms_and_the_path_not_in_the_repository(
    record: Path,
) -> None:
    assert fgraph([*THROUGH, *IDS], record).out == TEXT


def test_the_text_of_a_line_is_the_one_knowledge_prints(record: Path) -> None:
    known = fgraph(["knowledge", "--live", "--mark", "standing"], record).out
    governed = fgraph([*THROUGH, "src/gate.py", "other"], record).out.partition("Terms\n")[0]
    assert governed == "Governed by\n" + indent(known, "  ")


def test_the_json_lists_each_line_once_newest_first(record: Path) -> None:
    assert refs(record, *IDS) == ["S-0001#2", "S-0001#1"]


def test_the_json_holds_the_keys_of_several(record: Path) -> None:
    assert sorted(as_json(record, *IDS)) == ["governed_by", "ids", "kind", "missing", "terms"]


def test_the_json_names_the_ids_and_the_kind(record: Path) -> None:
    document = as_json(record, *IDS)
    assert (document["kind"], document["ids"]) == ("several", IDS)


def test_the_json_names_the_path_not_in_the_repository(record: Path) -> None:
    assert as_json(record, *IDS)["missing"] == ["src/new.py"]


def test_the_json_names_no_path_when_every_one_is_in_the_repository(record: Path) -> None:
    assert as_json(record, "src/gate.py", "gate")["missing"] == []


def test_the_json_lists_the_terms_the_lines_reach(record: Path) -> None:
    assert [part["name"] for part in as_json(record, *IDS)["terms"]] == ["gate", "lane"]


def test_the_json_lists_no_touched_by(record: Path) -> None:
    assert "touched_by" not in as_json(record, *IDS)


def test_a_term_gives_the_lines_about_a_term_under_it(record: Path) -> None:
    assert refs(record, "lane", "other") == ["S-0001#4", "S-0001#2"]


def test_an_open_line_is_left_out(record: Path) -> None:
    assert "S-0001#3" not in refs(record, "gate", "src/gate.py")


@pytest.mark.parametrize("id_", ["lane", "src/gate.py"])
def test_a_line_of_no_mark_is_left_out(unmarked: Path, id_: str) -> None:
    document = as_json(unmarked, id_, "src")
    listed = [part["ref"] for part in document["governed_by"]]
    reached = [part["name"] for part in document["terms"]]
    assert (listed, reached) == (["S-0001#2", "S-0001#1"], ["gate", "lane"])


def test_a_folder_gives_the_lines_that_govern_it_not_those_of_files_inside(record: Path) -> None:
    assert refs(record, "src", "other") == ["S-0001#4", "S-0001#1"]


def test_a_path_under_a_folder_a_line_governs_gives_that_line(record: Path) -> None:
    assert refs(record, "src/new.py", "other") == ["S-0001#4", "S-0001#1"]


def test_a_term_is_listed_only_where_a_line_found_reaches_it(record: Path) -> None:
    assert [part["name"] for part in as_json(record, "src", "other")["terms"]] == ["other"]


def test_no_standing_line_is_said_in_one_line(record: Path) -> None:
    outcome = fgraph([*THROUGH, "lib/none.py", "tests/none.py"], record)
    assert outcome.out == (
        "no live standing line of the record governs or is about lib/none.py, tests/none.py\n"
        "Not in the repository\n  lib/none.py\n  tests/none.py\n"
    )


def test_no_line_leaves_the_lists_of_the_json_empty(record: Path) -> None:
    document = as_json(record, "lib/none.py", "tests/none.py")
    assert (document["governed_by"], document["terms"]) == ([], [])


def test_a_mistyped_term_is_refused_with_nothing_on_stdout(record: Path) -> None:
    outcome = fgraph([*THROUGH, "gatee", "lane"], record)
    assert (outcome.status, outcome.out) == (2, "")


def test_a_mistyped_term_is_named_as_no_term(record: Path) -> None:
    assert "gatee is no term of the record" in last_error_line(
        fgraph([*THROUGH, "gatee", "lane"], record)
    )


def test_several_ids_without_through_are_refused_naming_it(record: Path) -> None:
    outcome = fgraph(["about", "gate", "lane"], record)
    assert (outcome.status, outcome.out, "--through" in last_error_line(outcome)) == (2, "", True)


def test_a_ref_is_refused(record: Path) -> None:
    assert fgraph([*THROUGH, "S-0001#2", "lane"], record).status == 2


def test_the_id_of_an_item_is_refused(record: Path) -> None:
    assert fgraph([*THROUGH, "S-0001", "lane"], record).status == 2


def test_a_path_outside_the_repository_is_refused_with_nothing_on_stdout(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=project, check=True)
    outcome = fgraph_on_git([*THROUGH, "../elsewhere.txt", "src/new.py"], project)
    assert (outcome.status, outcome.out) == (2, "")


def test_a_path_outside_the_repository_is_named_in_the_refusal(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=project, check=True)
    outcome = fgraph([*THROUGH, "../elsewhere.txt", "src/new.py"], project, open_git=open_git)
    assert "../elsewhere.txt" in last_error_line(outcome)


def test_one_id_through_gives_the_answer_it_gave_open_line_included(record: Path) -> None:
    assert fgraph([*THROUGH, "src/gate.py"], record).out == (
        "Governed by\n"
        "  finding  2026-01-01 UTC  S-0001#3  the gate may hold a lock  (open)\n"
        "  decision  2026-01-01 UTC  S-0001#2  the gate holds no state  (standing)\n"
        "  decision  2026-01-01 UTC  S-0001#1  the sources hold no state  (standing)\n"
        "Terms\n"
        "  gate  a check before a landing  (S-0001#3 about gate)\n"
        "  lane  a path of work at one time  (gate part of lane)\n"
    )
