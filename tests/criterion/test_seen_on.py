"""The form of the seen on of a Bug: a version or a commit sha, and any other text refused."""

import pytest

from flowgraph.criterion.seen_on import SeenOnError, make_seen_on

REFUSAL = (
    "--seen-on takes a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a commit sha of 7 to 40 "
    "hex digits, not '{text}'"
)


@pytest.mark.parametrize(
    "text",
    [
        "0.58.0",
        "v0.58.0",
        "fgraph 0.58.0",
        "0.0.0",
        "fgraph 1.10.2",
        "0123abc",
        "0123456789abcdef0123456789abcdef01234567",
    ],
)
def test_a_version_or_a_sha_is_taken_as_given(text: str) -> None:
    assert make_seen_on(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "a commit",
        "0.58",
        "0.58.0.1",
        "0.058.0",
        "fgraph v0.58.0",
        "v0.58",
        "0123ABC",
        "0123ab",
        "0123456789abcdef0123456789abcdef012345678",
        "0123abc and more",
        "",
        "   ",
    ],
)
def test_other_text_is_refused_with_the_line_of_the_two_forms(text: str) -> None:
    with pytest.raises(SeenOnError) as refused:
        make_seen_on(text)
    assert str(refused.value) == REFUSAL.format(text=text)
