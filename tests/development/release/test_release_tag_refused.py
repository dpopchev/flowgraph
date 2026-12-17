"""A release whose push of the tag git refuses keeps its lines and runs its install.

The tag is made and stays made, so the install of a release of delivery.install runs as after a
push taken; the refusal ends the error output and the status is 2. Main is not pushed after the
note of the install, since where git is set to push the tags along it would be refused too.
"""

from dataclasses import dataclass

import pytest

from flowgraph.development.commit import Said
from flowgraph.development.git import GitError
from flowgraph.development.release_install import HELD
from flowgraph.development.release_tag import pushed_tag
from flowgraph.record import make_config
from tests.development.release.test_release_install import (
    HEAD,
    INSTALLED_PUSHED,
    World,
)

pytestmark = pytest.mark.command

TAG = "v0.2.0"
PUSHED_ONLY = make_config("[delivery]\npush = true\n")


@dataclass
class Refusing(World):
    """The world of a release whose remote refuses every tag."""

    def push_tag(self, branch: str, tag: str) -> str:
        self.steps.append(("push-tag", tag))
        raise GitError("git failed: refused")


def refusal(world: Refusing) -> str:
    """The error line of the push of the tag, as pushed_tag raises it."""
    with pytest.raises(GitError) as error:
        pushed_tag(world.tree().release, TAG, HEAD, INSTALLED_PUSHED)
    return f"fgraph: error: {error.value}\n"


@pytest.fixture
def world() -> Refusing:
    return Refusing()


@pytest.fixture
def said(world: Refusing) -> Said:
    return world.released(INSTALLED_PUSHED)


def test_the_install_runs_after_the_tag_and_its_refused_push(world: Refusing, said: Said) -> None:
    assert world.kinds() == ["tag", "push-tag", "install", "save-install", "commit"]


def test_it_ends_with_the_status_2(said: Said) -> None:
    assert said.status == 2


def test_the_refusal_is_on_the_error_output_as_pushed_tag_raises_it(
    world: Refusing, said: Said
) -> None:
    assert said.warning == refusal(world)


def test_the_output_keeps_the_tag_and_the_install_and_says_main_waits(said: Said) -> None:
    waits = HELD.format(tag=TAG)
    assert said.out == f"tagged {TAG} at {HEAD}\ninstalled: make install passed\n{waits}"


def test_a_failing_install_warns_before_the_refusal(world: Refusing) -> None:
    failing = Refusing(status=3).released(INSTALLED_PUSHED)
    assert failing.warning.endswith(refusal(world)) and failing.warning != refusal(world)


def test_a_failing_install_ends_with_the_status_2_too() -> None:
    assert Refusing(status=3).released(INSTALLED_PUSHED).status == 2


def test_with_no_install_the_tag_line_stays_and_nothing_runs(world: Refusing) -> None:
    said = world.released(PUSHED_ONLY)
    assert (said.out, world.kinds()) == (f"tagged {TAG} at {HEAD}\n", ["tag", "push-tag"])
