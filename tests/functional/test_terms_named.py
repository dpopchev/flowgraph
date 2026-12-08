"""The criterion of S-0225: fgraph terms NAME... lists the named terms alone, run end to end.

Run as a process on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of two terms of the process, backlog and gate, and one of the project, churn."""
    fgraph(["add", "term", "backlog", "--means", "where the work waits"], tmp_path)
    fgraph(["add", "term", "gate", "--means", "a check"], tmp_path)
    fgraph(["add", "term", "churn", "--means", "a customer who left"], tmp_path)
    return tmp_path


class TestNamedTermsInText:
    def test_terms_named_lists_the_named_terms_grouped_as_the_whole_list_is(
        self, record: Path
    ) -> None:
        assert fgraph(["terms", "gate", "churn"], record).out == (
            "project (1)\n  churn  a customer who left\nprocess (1)\n  gate  a check\n"
        )

    def test_a_name_given_twice_is_listed_once(self, record: Path) -> None:
        assert (
            fgraph(["terms", "gate", "gate"], record).out == fgraph(["terms", "gate"], record).out
        )


class TestNamedTermsInJson:
    def test_terms_json_named_lists_the_named_terms_in_the_json_of_the_whole_list(
        self, record: Path
    ) -> None:
        listed = json.loads(fgraph(["terms", "--format", "json", "gate", "churn"], record).out)
        assert [t["name"] for t in listed] == ["churn", "gate"]


class TestAName:
    def test_a_name_that_is_no_term_is_refused_as_show_refuses_it(self, record: Path) -> None:
        refused: Outcome = fgraph(["terms", "gate", "nope"], record)
        assert refused.err == fgraph(["show", "nope"], record).err
