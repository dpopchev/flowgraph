"""The commands that deliver a record, and what each runs: the lines of `fgraph delivery`.

The commit of a last Task, a landing and a release, each one line of its steps, read from the
configuration alone. A step that is off says the command that sets it. Pure: nothing is read,
written or run here.
"""

from typing import assert_never

from flowgraph.record import (
    DEVELOPMENT_ENABLED,
    DEVELOPMENT_GATE,
    DEVELOPMENT_MODE,
    Config,
    Gated,
    InstalledBy,
    Mode,
)
from flowgraph.record.config_key import (
    DELIVERY_BUMP,
    DELIVERY_INSTALL,
    DELIVERY_PUSH,
    DELIVERY_TAG,
)
from flowgraph.record.layers import (
    BumpedBy,
    InstallAt,
    MainTakes,
    NotBumped,
    NotInstalled,
    TagAt,
    Ungated,
)

NO_DEVELOPMENT = f"no landing exists and no gate runs until {DEVELOPMENT_ENABLED} is true"
NO_TRUNK_LANDING = f"no landing exists under {DEVELOPMENT_MODE} = {Mode.TRUNK.value}"


def _off(step: str, key: str, value: str) -> str:
    """A step that is off, with the command that sets it."""
    return f"{step}: off -- fgraph config set {key} {value}"


def _gate(config: Config) -> str:
    """The gate of a commit and of a landing."""
    match config.development.gate:
        case Gated(command):
            return f"gate: {command}"
        case Ungated():
            return _off("gate", DEVELOPMENT_GATE, "COMMAND")
        case _ as unreachable:
            assert_never(unreachable)


def _push(config: Config) -> str:
    """The push of a landing and of a release, by a pull request where main takes those alone."""
    if not config.delivery.push:
        return _off("push", DELIVERY_PUSH, "true")
    match config.delivery.main:
        case MainTakes.PUSH:
            return "push: on"
        case MainTakes.PULL_REQUEST:
            return "push: on, by a pull request"
        case _ as unreachable:
            assert_never(unreachable)


def _tag_of_landing(config: Config) -> str:
    """The tag a landing makes at the close delivery.tag names."""
    match config.delivery.tag:
        case TagAt.FEATURE_CLOSE | TagAt.CLOSE as at:
            return f"tag: {at.value}"
        case TagAt.NONE:
            return _off("tag", DELIVERY_TAG, TagAt.CLOSE.value)
        case _ as unreachable:
            assert_never(unreachable)


def _bump(config: Config) -> str:
    """The bump of a release."""
    match config.delivery.bump:
        case BumpedBy(command):
            return f"bump: {command}"
        case NotBumped():
            return _off("bump", DELIVERY_BUMP, '"COMMAND {version}"')
        case _ as unreachable:
            assert_never(unreachable)


def _install(config: Config) -> str:
    """The install a landing and a release end by."""
    match config.delivery.install:
        case InstalledBy(command):
            return f"install: {command}"
        case NotInstalled():
            return _off("install", DELIVERY_INSTALL, "COMMAND")
        case _ as unreachable:
            assert_never(unreachable)


def _install_of_landing(config: Config) -> list[str]:
    """The install step of a landing, none where it never installs.

    Under install_at release a landing installs when it tags, so no step with no tag set.
    """
    if config.delivery.install_at is not InstallAt.RELEASE:
        return [_install(config)]
    if config.delivery.tag is TagAt.NONE:
        return []
    match config.delivery.install:
        case InstalledBy():
            return [f"{_install(config)}, when it tags"]
        case NotInstalled():
            return [_install(config)]
        case _ as unreachable:
            assert_never(unreachable)


def _warning(nothing: str, off: str) -> str:
    """The warning of a step that is off: what did not happen, and the command that sets it."""
    return f"fgraph: warning: {nothing}: {off}\n"


def unchecked_warning(config: Config) -> str:
    """The warning that a landing of a record with no gate checked nothing; empty with one set."""
    match config.development.gate:
        case Gated():
            return ""
        case Ungated():
            return _warning("nothing was checked", _gate(config))
        case _ as unreachable:
            assert_never(unreachable)


def undelivered_warnings(config: Config) -> str:
    """The warnings that a release installed nothing and pushed nothing, in that order; empty
    with delivery.install set and delivery.push true."""
    match config.delivery.install:
        case InstalledBy():
            uninstalled = ""
        case NotInstalled():
            uninstalled = _warning("nothing was installed", _install(config))
        case _ as unreachable:
            assert_never(unreachable)
    if config.delivery.push:
        return uninstalled
    return uninstalled + _warning("main and the tag were not pushed", _push(config))


def _move(name: str, steps: list[str]) -> str:
    """The line of a command that delivers: its name and its steps in the order they run."""
    return f"{name}: {'; '.join(steps)}"


def _commit_line(config: Config) -> str:
    return _move("commit of a last Task", [_gate(config)])


def _landing_line(config: Config) -> str:
    steps = [
        _gate(config),
        f"merge: {config.development.merge.value}",
        _push(config),
        _tag_of_landing(config),
    ]
    steps += _install_of_landing(config)
    return _move("landing", steps)


def _release_line(config: Config) -> str:
    return _move("release", [_bump(config), "tag: the next v*", _push(config), _install(config)])


def delivery_said(config: Config) -> str:
    """What fgraph delivery prints under that configuration, one line each.

    With the development off the release alone runs; under the trunk there is no landing.
    """
    if not config.development.enabled:
        lines = [NO_DEVELOPMENT, _release_line(config)]
    else:
        match config.development.mode:
            case Mode.BRANCH:
                landing = _landing_line(config)
                lines = [_commit_line(config), landing, _release_line(config)]
            case Mode.TRUNK:
                lines = [NO_TRUNK_LANDING, _commit_line(config), _release_line(config)]
            case _ as unreachable:
                assert_never(unreachable)
    return "".join(f"{line}\n" for line in lines)
