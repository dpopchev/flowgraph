"""The criterion of S-0325: brief, about, graph, shortfall and knowledge take a Risk as they take
the other kinds, and no command warns that it does not read one.

Run end to end through `run` on the files of a record in a temporary directory. Each group of
tests ends its mark with the Task that makes it pass.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional import command
from tests.functional.command import Outcome, files_of

pytestmark = pytest.mark.functional

ADD = ("add", "risk", "The cache goes stale", "--trigger", "a stale read", "--impact", "wrong")
STORY = ("add", "story", "A story", "--given", "a", "--when", "b", "--then", "c")
UNDER = ("--parent", "F-0001", "--complexity", "low")
TASK = ("add", "task", "Purge the cache", "--parent", "R-0001", "--output", "cache.txt is there")
BUG = ("add", "bug", "A bug", "--observed", "o", "--expected", "e", "--steps", "s")
SETS = (
    ("config", "set", "development.enabled", "true"),
    ("config", "set", "development.driver", "agent"),
)
RECORD = (
    *SETS,
    ("add", "term", "lane", "--means", "a path of work"),
    ("add", "feature", "A feature", "--criterion", "it holds"),
    (*STORY, "--about", "lane", *UNDER),
    ("add", "task", "Do it", "--parent", "S-0001", "--output", "x", "--check", "false"),
    (*ADD, "--response", "purge it", "--about", "lane", "--filed-during", "S-0001", *UNDER),
    (*TASK, "--check", "true", "--description", "Changes cache.txt"),
    ("note", "R-0001", "--finding", "a fact", "--about", "lane"),
    ("note", "R-0001", "--decision", "keep the key", "--governs", "cache.txt", "--about", "lane"),
    ("add", "risk", "A bare risk", "--trigger", "t2", "--impact", "i2"),
    (
        "add",
        "risk",
        "A waiting risk",
        "--trigger",
        "t3",
        "--impact",
        "i3",
        "--depends-on",
        "S-0001",
    ),
    (*BUG, "--seen-on", "0.58.0", "--filed-during", "R-0001", "--about", "lane"),
    ("complete", "R-0002", "--answer", "accepted", "--decision", "kept as is"),
)
WARNING = "not implemented yet"


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a term, a Feature, a Story, a Bug and three Risks."""
    command.runs(tmp_path, *RECORD, load_config=read_config)
    return tmp_path


def fgraph(argv: Sequence[str], held: Path) -> Outcome:
    """The run of the command on the record, its configuration read."""
    return command.fgraph(argv, held, load_config=read_config)


def answered(argv: Sequence[str], held: Path) -> Outcome:
    """The run of the command, which must exit 0 and say nothing on the error output."""
    done = fgraph(argv, held)
    assert (done.status, done.err) == (0, "")
    return done


def edges_of(held: Path) -> set[tuple[str, str, str]]:
    """The edges of fgraph graph as (kind, from, to)."""
    document = json.loads(answered(("graph",), held).out)
    return {(each["kind"], each["from"], each["to"]) for each in document["edges"]}


@pytest.mark.xfail(strict=True, reason="graph")
def test_the_graph_holds_a_risk_as_a_node_with_its_edges(held: Path) -> None:
    document = json.loads(answered(("graph",), held).out)
    risks = {node["id"]: (node["kind"], node["bucket"]) for node in document["nodes"]}
    assert (risks["R-0001"], risks["R-0002"], risks["R-0003"]) == (
        ("risk", "backlog"),
        ("risk", "completed"),
        ("risk", "backlog"),
    )
    assert {
        ("under", "R-0001", "F-0001"),
        ("about", "R-0001", "lane"),
        ("filed during", "R-0001", "S-0001"),
        ("task of", "T-0002", "R-0001"),
        ("depends on", "R-0003", "S-0001"),
        ("filed during", "B-0001", "R-0001"),
    } <= edges_of(held)


@pytest.mark.xfail(strict=True, reason="graph")
def test_shortfall_reports_a_risk_about_no_term_and_none_for_no_task_or_complexity(
    held: Path,
) -> None:
    document = json.loads(answered(("shortfall", "--format", "json"), held).out)
    kinds = {
        each["kind"]: [found["subject"] for found in each["found"]] for each in document["kinds"]
    }
    assert kinds["item-about-no-term"] == ["F-0001", "R-0003", "R-0002"]
    assert len(kinds) == 7
    assert "R-0003" not in answered(("shortfall",), held).out.split("term-nothing-is-about")[1]


@pytest.mark.xfail(strict=True, reason="lines")
def test_knowledge_lists_the_lines_of_a_risk_that_is_not_completed(held: Path) -> None:
    listed = answered(("knowledge",), held).out
    assert (
        "R-0001#1  a fact  (about lane)" in listed,
        "R-0001#2  keep the key  (about lane)  (governs cache.txt)" in listed,
        "R-0002#1  kept as is (answer accepted)  (standing)" in listed,
    ) == (True, True, True)
    about = answered(("knowledge", "--about", "lane"), held).out
    assert (about.count("R-0001#"), "R-0002#" in about) == (2, False)
    assert answered(("knowledge", "--mark", "standing"), held).out.count("R-0001#") == 0


@pytest.mark.xfail(strict=True, reason="lines")
def test_show_and_place_of_a_line_of_a_risk_read_it(held: Path) -> None:
    shown = answered(("show", "R-0001#1"), held)
    assert shown.out == "2026-01-01 UTC  finding  R-0001#1  a fact  (about lane)\n"
    placed = answered(("place", "R-0001#1", "--side", "project"), held)
    assert placed.out == "placed R-0001#1 on project\n"


@pytest.mark.xfail(strict=True, reason="brief")
def test_the_brief_of_a_risk_holds_its_parts_its_tasks_its_lines_and_its_terms(held: Path) -> None:
    brief = answered(("brief", "R-0001"), held).out
    for text in (
        "  trigger      a stale read\n  impact       wrong\n  response     purge it\n",
        "Tasks (1)\n  T-0002  Purge the cache\n",
        "Feature\n  F-0001  backlog  A feature\n",
        "Governed by\n  decision  2026-01-01 UTC  R-0001#2  keep the key\n",
        "Terms (1)\n  lane  a path of work\n",
    ):
        assert text in brief
    document = json.loads(answered(("brief", "R-0001", "--format", "json"), held).out)
    assert (document["kind"], document["criterion"]["trigger"]) == ("risk", "a stale read")
    assert [each["item"] for each in document["governed_by"]] == ["R-0001"]
    assert "  answer       accepted\n" in answered(("brief", "R-0002"), held).out


@pytest.mark.xfail(strict=True, reason="brief")
def test_the_brief_of_a_risk_with_no_started_task_is_refused_for_not_named(held: Path) -> None:
    refused = fgraph(("brief", "R-0001", "--not-named"), held)
    assert (refused.status, refused.out, "R-0001 has no started Task" in refused.err) == (
        2,
        "",
        True,
    )


@pytest.mark.xfail(strict=True, reason="brief")
def test_about_of_a_risk_its_feature_its_term_and_the_items_around_it(held: Path) -> None:
    about = answered(("about", "R-0001"), held).out
    assert "  feature (1)\n    F-0001  backlog  A feature\n" in about
    assert "  filed during (1)\n    S-0001  backlog  A story\n" in about
    assert "  filed here (1)\n    B-0001  backlog  A bug\n" in about
    assert "  knowledge (2)\n" in about
    assert (
        "  risks (1)\n    R-0001  backlog  The cache goes stale\n"
        in answered(("about", "F-0001"), held).out
    )
    story = answered(("about", "S-0001"), held).out
    assert ("filed here (1)\n    R-0001" in story, "depended on by (1)\n    R-0003" in story) == (
        True,
        True,
    )
    assert json.loads(answered(("about", "R-0001", "--format", "json"), held).out)["kind"] == "risk"


@pytest.mark.xfail(strict=True, reason="brief")
def test_about_of_a_term_lists_its_risk_and_its_lines_through_the_edges(held: Path) -> None:
    through = answered(("about", "lane", "--through"), held).out
    assert "  R-0001  backlog  The cache goes stale  (about lane)\n" in through
    assert "R-0001#2  keep the key  (governs cache.txt)" in through
    assert "R-0001" in answered(("about", "lane"), held).out
    waits = answered(("about", "R-0003", "--through"), held).out
    assert "S-0001  backlog  A story" in waits


@pytest.mark.xfail(strict=True, reason="brief")
def test_show_of_an_item_a_risk_was_filed_during_lists_it_and_the_goal_warns_of_none(
    held: Path,
) -> None:
    assert "  filed here   R-0001\n" in answered(("show", "S-0001"), held).out
    shown = json.loads(answered(("show", "S-0001", "--format", "json"), held).out)
    assert shown["filed_here"] == ["R-0001"]
    assert answered(("goal", "F-0001"), held).out.startswith("/goal Develop F-0001 ")


@pytest.mark.xfail(strict=True, reason="end")
@pytest.mark.parametrize(
    "argv",
    [
        (*STORY, "--depends-on", "R-0001"),
        (*STORY, "--amends", "R-0001"),
        ("add", "risk", "X", "--trigger", "a", "--impact", "b", "--depends-on", "R-0001"),
        ("amend", "S-0001", "--depends-on", "R-0001"),
        ("amend", "R-0003", "--depends-on", "R-0001"),
        ("remove", "S-0001", "--superseded-by", "R-0001"),
    ],
    ids=" ".join,
)
def test_a_risk_named_by_a_relation_is_refused_for_good_and_nothing_is_written(
    argv: Sequence[str], held: Path
) -> None:
    before = files_of(held / ".fgraph")
    refused = fgraph(argv, held)
    said = "fgraph: error: 'R-0001' is no Story, Upkeep, Bug or Spike id"
    assert (refused.status, refused.out, refused.err.splitlines()[-1]) == (2, "", said)
    assert files_of(held / ".fgraph") == before


@pytest.mark.xfail(strict=True, reason="end")
def test_no_command_prints_that_it_does_not_read_a_risk(held: Path) -> None:
    said = {
        " ".join(argv): fgraph(argv, held).err
        for argv in (
            ("brief", "R-0001"),
            ("about", "R-0001"),
            ("about", "lane", "--through"),
            ("graph",),
            ("shortfall",),
            ("knowledge",),
            ("show", "S-0001"),
            ("show", "R-0001#1"),
            ("watch", "--count", "1"),
        )
    }
    assert [command for command, err in said.items() if WARNING in err] == []
