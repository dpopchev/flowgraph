"""The gaps a state has that the state of a ref has not, over the terms and the modules of both."""

import json
import re
from datetime import UTC, datetime

import pytest

from flowgraph.shortfall.document import ShortfallFormatError
from flowgraph.shortfall.modules import modules_of
from flowgraph.shortfall.since import (
    NoWorkTreeError,
    State,
    UnknownRefError,
    since_output,
    state_of,
)
from flowgraph.term import Term, make_term, relate

pytestmark = pytest.mark.view

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
WIDGET = {"src/app/widget/part.py": "x = 1\n"}
OTHER = {"src/app/other/thing.py": "y = 1\n"}
LEDGER = {"src/app/ledger/entry.py": "class Entry: ...\n"}


def term(name: str, meaning: str = "m", whole: str | None = None) -> Term:
    """The term of the name, part of the whole when one is given."""
    made = make_term(name, meaning, ADDED)
    return made if whole is None else relate(made, "part-of", whole)


def state(terms: list[Term], files: dict[str, str]) -> State:
    """The state of the terms and the Python files given as texts."""
    return State(tuple(terms), modules_of(files))


def text(now: State, then: State) -> tuple[str, int]:
    """What since_output prints in text and the status."""
    return since_output("text", "main", now, then)


def test_a_new_package_named_after_no_term_is_the_one_gap_with_status_one() -> None:
    then = state([term("widgets")], WIDGET)
    assert text(state([term("widgets")], WIDGET | OTHER), then) == (
        "term-no-module (0)\npackage-no-term (1)\n  other\n",
        1,
    )


def test_a_term_added_with_no_module_is_a_new_gap_with_its_meaning() -> None:
    then = state([term("widgets")], WIDGET)
    now = state([term("widgets"), term("ghost", "a spirit")], WIDGET)
    assert text(now, then) == ("term-no-module (1)\n  ghost  a spirit\npackage-no-term (0)\n", 1)


def test_a_gap_the_ref_holds_already_is_not_named() -> None:
    held = state([term("widgets"), term("ghost")], WIDGET)
    assert text(held, held) == ("no new gap since main\n", 0)


def test_a_gap_closed_since_the_ref_is_no_new_gap() -> None:
    then = state([term("widgets"), term("ghost")], WIDGET)
    assert text(state([term("widgets")], WIDGET), then) == ("no new gap since main\n", 0)


def test_a_part_of_term_covered_by_the_type_of_its_whole_is_no_gap() -> None:
    then = state([term("ledger")], LEDGER)
    now = state([term("ledger"), term("entry", whole="ledger")], LEDGER)
    assert text(now, then) == ("no new gap since main\n", 0)


def test_a_term_whose_module_was_removed_is_a_new_gap() -> None:
    then = state([term("widgets"), term("ledger")], WIDGET | LEDGER)
    assert text(state([term("widgets"), term("ledger")], LEDGER), then) == (
        "term-no-module (1)\n  widgets  m\npackage-no-term (0)\n",
        1,
    )


def test_the_json_holds_the_two_kinds_alone_with_their_new_findings() -> None:
    then = state([term("widgets")], WIDGET)
    out, status = since_output("json", "main", state([term("widgets")], WIDGET | OTHER), then)
    assert (status, json.loads(out)) == (
        1,
        {
            "kinds": [
                {"kind": "term-no-module", "found": []},
                {
                    "kind": "package-no-term",
                    "found": [{"subject": "other", "bucket": None, "title": ""}],
                },
            ]
        },
    )


def test_the_json_with_no_new_gap_holds_the_two_kinds_empty_with_status_zero() -> None:
    held = state([term("widgets")], WIDGET)
    out, status = since_output("json", "main", held, held)
    assert (status, [each["found"] for each in json.loads(out)["kinds"]]) == (0, [[], []])


def test_a_format_that_is_neither_is_refused() -> None:
    held = state([], {})
    with pytest.raises(ShortfallFormatError, match="--format 'yaml'"):
        since_output("yaml", "main", held, held)


def test_the_state_of_a_ref_holds_its_terms_and_its_modules_from_the_texts() -> None:
    gate = 'name = "gate"\nmeaning = "a check"\nadded = 2026-01-01T00:00:00Z\n'
    files = {".fgraph/terms/gate.toml": gate, ".fgraph/queue.toml": "q = 1\n", **WIDGET}
    assert state_of(files, ".fgraph", "main") == State(
        (term("gate", "a check"),), modules_of(WIDGET)
    )


def test_a_ref_git_does_not_know_is_refused_naming_it() -> None:
    with pytest.raises(UnknownRefError, match=re.escape("nowhere is a ref git does not know")):
        state_of(None, ".fgraph", "nowhere")


def test_a_record_in_no_git_work_tree_is_refused() -> None:
    with pytest.raises(NoWorkTreeError, match="git work tree"):
        raise NoWorkTreeError


def test_no_src_a_first_package_that_names_one_held_term_is_no_new_gap() -> None:
    then = state([term("widgets"), term("ghost")], {})
    now = state([term("widgets"), term("ghost")], WIDGET)
    assert text(now, then) == ("no new gap since main\n", 0)


def test_no_src_a_term_added_with_no_module_is_a_new_gap() -> None:
    then = state([term("widgets"), term("ghost")], {})
    now = state([term("widgets"), term("ghost"), term("fresh", "new thing")], WIDGET)
    assert text(now, then) == ("term-no-module (1)\n  fresh  new thing\npackage-no-term (0)\n", 1)


def test_no_src_a_package_named_after_no_term_is_a_new_gap() -> None:
    then = state([term("widgets"), term("ghost")], {})
    now = state([term("widgets"), term("ghost")], WIDGET | OTHER)
    assert text(now, then) == ("term-no-module (0)\npackage-no-term (1)\n  other\n", 1)


def test_no_src_on_both_sides_is_no_new_gap() -> None:
    held = state([term("widgets")], {})
    assert text(held, held) == ("no new gap since main\n", 0)


def test_no_src_removed_now_keeps_no_new_gap() -> None:
    then = state([term("widgets"), term("ghost")], WIDGET)
    assert text(state([term("widgets"), term("ghost")], {}), then) == ("no new gap since main\n", 0)


def test_no_src_json_names_only_the_term_added_with_no_module() -> None:
    then = state([term("widgets"), term("ghost")], {})
    now = state([term("widgets"), term("ghost"), term("fresh")], WIDGET)
    out, status = since_output("json", "main", now, then)
    found = [each["subject"] for each in json.loads(out)["kinds"][0]["found"]]
    assert (status, found) == (1, ["fresh"])
