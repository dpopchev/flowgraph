"""The criterion of S-0302: a Bug's seen on is a version or a commit sha, at an add and an amend.

fgraph add bug and fgraph amend --seen-on take a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a
commit sha of 7 to 40 lowercase hex digits; any other text exits 2 with the line of the two forms
and changes nothing. Run end to end on a record in a temporary directory, through the file adapters.
The refusals are strict xfails until the rule is wired into add and amend.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_BUG = [
    *("add", "bug", "a bug title", "--observed", "it fails", "--expected", "it works"),
    *("--steps", "fgraph init"),
]
LINE = (
    "fgraph: error: --seen-on takes a version (0.58.0, v0.58.0 or fgraph 0.58.0) "
    "or a commit sha of 7 to 40 hex digits, not '{text}'"
)
TAKEN = ["0.58.0", "v0.58.0", "fgraph 0.58.0", "0123abc", "0123456789abcdef0123456789abcdef01234567"]
XFAIL = pytest.mark.xfail(strict=True)
REFUSED = [
    pytest.param("a commit", marks=XFAIL, id="words"),
    pytest.param("0.58", marks=XFAIL, id="two-numbers"),
    pytest.param("0.58.0.1", marks=XFAIL, id="four-numbers"),
    pytest.param("fgraph v0.58.0", marks=XFAIL, id="version-after-text"),
    pytest.param("0123ABC", marks=XFAIL, id="upper-case-sha"),
    pytest.param("0123ab", marks=XFAIL, id="six-digit-sha"),
    pytest.param("0123456789abcdef0123456789abcdef012345678", marks=XFAIL, id="41-digit-sha"),
    pytest.param("", marks=XFAIL, id="blank"),
]


@pytest.mark.parametrize("seen_on", TAKEN)
def test_add_bug_takes_a_version_or_a_sha(tmp_path: Path, seen_on: str) -> None:
    added = fgraph([*ADD_BUG, "--seen-on", seen_on], tmp_path)
    assert (added.status, added.out) == (0, "added B-0001\n")


@pytest.mark.parametrize("seen_on", REFUSED)
def test_add_bug_refuses_other_text_and_adds_nothing(tmp_path: Path, seen_on: str) -> None:
    refused = fgraph([*ADD_BUG, "--seen-on", seen_on], tmp_path)
    assert (refused.status, refused.err.splitlines()[-1]) == (2, LINE.format(text=seen_on))
    assert fgraph(["show", "B-0001"], tmp_path).status != 0


@pytest.mark.parametrize("seen_on", TAKEN)
def test_amend_takes_a_version_or_a_sha(tmp_path: Path, seen_on: str) -> None:
    fgraph([*ADD_BUG, "--seen-on", "fgraph 0.57.0"], tmp_path)
    amended = fgraph(["amend", "B-0001", "--seen-on", seen_on], tmp_path)
    assert amended.status == 0


@pytest.mark.parametrize("seen_on", REFUSED)
def test_amend_refuses_other_text_and_keeps_the_seen_on(tmp_path: Path, seen_on: str) -> None:
    fgraph([*ADD_BUG, "--seen-on", "fgraph 0.57.0"], tmp_path)
    refused = fgraph(["amend", "B-0001", "--seen-on", seen_on], tmp_path)
    assert (refused.status, refused.err.splitlines()[-1]) == (2, LINE.format(text=seen_on))
    assert "  seen on      fgraph 0.57.0\n" in fgraph(["show", "B-0001"], tmp_path).out
