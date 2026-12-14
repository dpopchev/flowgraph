"""The criterion of B-0182: the helps of add term and relate say where they write.

A term and a relation are written on main alone, and a call on the branch of a work item,
wi/ID-slug, is refused. Run in process on no record: the help of a command needs none.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

MAIN_ALONE = "main alone"
BRANCH_OF_ITEM = "wi/ID-slug"
REFUSED = "refused"


def _says_where_written(helped: Outcome) -> tuple[int, bool, bool, bool]:
    """The exit status of the help, then whether its text says each of the three facts."""
    text = " ".join(helped.out.split())
    return (
        helped.status,
        MAIN_ALONE in text,
        BRANCH_OF_ITEM in text,
        REFUSED in text,
    )


@pytest.mark.xfail(strict=True, reason="B-0182: the help of add term does not say where it writes")
def test_add_term_help_says_where_a_term_is_written(tmp_path: Path) -> None:
    helped = fgraph(["add", "term", "--help"], tmp_path, record=False)
    assert _says_where_written(helped) == (0, True, True, True)


@pytest.mark.xfail(strict=True, reason="B-0182: the help of relate does not say where it writes")
def test_relate_help_says_where_a_relation_is_written(tmp_path: Path) -> None:
    helped = fgraph(["relate", "--help"], tmp_path, record=False)
    assert _says_where_written(helped) == (0, True, True, True)
