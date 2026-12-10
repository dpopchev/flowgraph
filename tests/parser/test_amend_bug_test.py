"""The option --test of amend: the test of a Bug filed with one is rewritten, no form is moved."""

from typing import cast

import pytest

from flowgraph.criterion import Defect, Failing, FailingTestError, Reproduced
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import amendment_given
from flowgraph.store.store import Store
from flowgraph.work_item import Amendment, NoSuchPartError
from flowgraph.work_item.amend_criterion import amended_criterion

pytestmark = pytest.mark.edge

FAILING = Failing("o", "e", "a.py::n", "v1")
# No term or dependency is given, so the store is never read.
NO_STORE = cast(Store, None)


def amendment(*argv: str) -> Amendment:
    """The amendment the arguments of an amend of B-0001 give."""
    args = build_command_line().parser.parse_args(["amend", "B-0001", *argv])
    return amendment_given(args, None, NO_STORE)


def test_a_test_rewrites_the_test_of_a_failing() -> None:
    amended = amended_criterion("B-0001", FAILING, amendment("--test", "b.py::m"))
    assert amended == Failing("o", "e", "b.py::m", "v1")


def test_a_malformed_test_is_refused() -> None:
    with pytest.raises(FailingTestError):
        amended_criterion("B-0001", FAILING, amendment("--test", "b.py"))


def test_steps_on_a_failing_are_refused_naming_it() -> None:
    with pytest.raises(NoSuchPartError, match=r"^B-0001 has no steps: it states "):
        amended_criterion("B-0001", FAILING, amendment("--steps", "s"))


@pytest.mark.parametrize("was", [Reproduced("o", "e", "s", "v1"), Defect("o", "e")])
def test_a_test_on_a_bug_of_another_form_is_refused_naming_it(was: Reproduced | Defect) -> None:
    with pytest.raises(NoSuchPartError, match=r"^B-0001 has no test: it states "):
        amended_criterion("B-0001", was, amendment("--test", "b.py::m"))
