"""The criterion of S-0193: fgraph terms lists the terms of the project apart from the process's.

A term is of the process when its name is one of the 22 names fgraph holds, else of the project.
Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def add_process_terms(cwd: Path) -> None:
    """Add backlog and gate, two terms of the process, to the record in cwd."""
    fgraph(["add", "term", "backlog", "--means", "where the work waits"], cwd)
    fgraph(["add", "term", "gate", "--means", "a check"], cwd)


class TestARecordOfTermsOfTheProcessAndOfTheProject:
    @pytest.fixture
    def listed(self, tmp_path: Path) -> Outcome:
        add_process_terms(tmp_path)
        fgraph(["add", "term", "churn", "--means", "a customer who left"], tmp_path)
        return fgraph(["terms"], tmp_path)

    def test_terms_lists_the_term_of_the_project_apart_from_those_of_the_process(
        self, listed: Outcome
    ) -> None:
        assert listed.out == (
            "project (1)\n  churn  a customer who left\n"
            "process (2)\n  backlog  where the work waits\n  gate  a check\n"
        )


class TestARecordOfTermsOfTheProcessAlone:
    def test_a_record_of_terms_of_the_process_alone_lists_no_project(self, tmp_path: Path) -> None:
        add_process_terms(tmp_path)
        assert fgraph(["terms"], tmp_path).out == (
            "process (2)\n  backlog  where the work waits\n  gate  a check\n"
        )


class TestARecordOfTermsOfTheProjectAlone:
    def test_a_record_of_terms_of_the_project_alone_lists_no_process(self, tmp_path: Path) -> None:
        fgraph(["add", "term", "churn", "--means", "a customer who left"], tmp_path)
        assert fgraph(["terms"], tmp_path).out == "project (1)\n  churn  a customer who left\n"
