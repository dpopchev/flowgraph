"""The configuration through fgraph: every key of it shown, one key of it set.

A key is listed dotted, `development.enabled`, with its value as the file writes it, at its
default when the file leaves it out. A key that holds no value -- no limit, no gate, no age, no
archive -- is listed as `none`, which is no value of the file, so no text is mistaken for it. A
set writes one key among the settings of the record and keeps the others; its value arrives as a
text and is read by what the key takes, never guessed from the text.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import assert_never

from flowgraph.across.held_value import board, bump, command, install, most
from flowgraph.across.tracker_keys import TRACKER_SETTINGS
from flowgraph.item.commands import Written
from flowgraph.record.archive import ARCHIVE_BOARD
from flowgraph.record.config import (
    CONFIG,
    DELIVERY_APPROVER,
    DELIVERY_BUMP,
    DELIVERY_INSTALL,
    DELIVERY_INSTALL_AT,
    DELIVERY_MAIN,
    DELIVERY_PUSH,
    DELIVERY_TAG,
    DEVELOPMENT_APPROVER,
    DEVELOPMENT_BRANCH_MAX,
    DEVELOPMENT_DRIVER,
    DEVELOPMENT_ENABLED,
    DEVELOPMENT_GATE,
    DEVELOPMENT_LINT,
    DEVELOPMENT_MERGE,
    DEVELOPMENT_MODE,
    DEVELOPMENT_PARALLEL,
    DEVELOPMENT_SHARED_PATHS,
    DEVELOPMENT_TEST_PATHS,
    GIT_COMMIT,
    Config,
    ConfigError,
    LoadSettings,
    SaveSettings,
    Settings,
    make_config,
)
from flowgraph.record.config_key import ABOUT_EXCLUDE, ABOUT_REGIONS
from flowgraph.record.config_none import none_refusal
from flowgraph.record.config_text import settings_text
from flowgraph.record.layers import age_text
from flowgraph.record.limits import ALL, LIMITS_AGENT, LIMITS_STARTED
from flowgraph.record.listing import (
    STATUS_BACKLOG,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    STATUS_INBOX,
    STATUS_OUTSIDE,
    STATUS_REMOVED,
    STATUS_RISKS,
    WATCH_BUCKETS,
    buckets_text,
    listed_text,
)
from flowgraph.record.time_zone import TIME_ZONE

# How a key that holds no value is listed: no value of the file.
NONE = "none"

# A value of the file, as a key holds it.
Value = bool | int | str

# The text of a whole number, as a count is given on the command line.
_WHOLE = re.compile(r"-?[0-9]+")

# The texts of the two values of a truth, as the file writes them.
_TRUTHS = {"true": True, "false": False}


class Takes(Enum):
    """What a key takes in the file: how the text of its value is read."""

    TRUTH = "true or false"
    COUNT = "a whole number"
    TEXT = "a text"


@dataclass(frozen=True)
class Key:
    """A key of the configuration: its dotted name, what it takes and its value there.

    `held` is the value a configuration holds under the key, None when it holds none.
    """

    name: str
    takes: Takes
    held: Callable[[Config], Value | None]


@dataclass(frozen=True)
class SettingSet:
    """A key set: what the write says with the message of its commit, and the configuration left."""

    written: Written
    config: Config


# Every key of the configuration, in the order it is listed.
KEYS = (
    Key(GIT_COMMIT, Takes.TRUTH, lambda config: config.git.commit),
    Key(DEVELOPMENT_ENABLED, Takes.TRUTH, lambda config: config.development.enabled),
    Key(DEVELOPMENT_PARALLEL, Takes.COUNT, lambda config: most(config.development.parallel)),
    Key(DEVELOPMENT_MERGE, Takes.TEXT, lambda config: config.development.merge.value),
    Key(DEVELOPMENT_GATE, Takes.TEXT, lambda config: command(config.development.gate)),
    Key(DEVELOPMENT_DRIVER, Takes.TEXT, lambda config: config.development.driver.value),
    Key(DEVELOPMENT_MODE, Takes.TEXT, lambda config: config.development.mode.value),
    Key(DEVELOPMENT_BRANCH_MAX, Takes.TEXT, lambda c: age_text(c.development.branch_max)),
    Key(DEVELOPMENT_APPROVER, Takes.TEXT, lambda config: config.development.approver.value),
    Key(DEVELOPMENT_TEST_PATHS, Takes.TEXT, lambda c: ", ".join(c.development.test_paths)),
    Key(DEVELOPMENT_SHARED_PATHS, Takes.TEXT, lambda c: ", ".join(c.development.shared_paths)),
    Key(DEVELOPMENT_LINT, Takes.TEXT, lambda config: config.development.lint),
    Key(ABOUT_REGIONS, Takes.TEXT, lambda c: ", ".join(c.about.regions)),
    Key(ABOUT_EXCLUDE, Takes.TEXT, lambda c: ", ".join(c.about.exclude) or None),
    Key(DELIVERY_PUSH, Takes.TRUTH, lambda config: config.delivery.push),
    Key(DELIVERY_TAG, Takes.TEXT, lambda config: config.delivery.tag.value),
    Key(DELIVERY_BUMP, Takes.TEXT, lambda config: bump(config.delivery.bump)),
    Key(DELIVERY_INSTALL, Takes.TEXT, lambda config: install(config.delivery.install)),
    Key(DELIVERY_INSTALL_AT, Takes.TEXT, lambda config: config.delivery.install_at.value),
    Key(DELIVERY_MAIN, Takes.TEXT, lambda config: config.delivery.main.value),
    Key(DELIVERY_APPROVER, Takes.TEXT, lambda config: config.delivery.approver.value),
    Key(LIMITS_STARTED, Takes.COUNT, lambda config: most(config.limits.started) or ALL),
    Key(LIMITS_AGENT, Takes.COUNT, lambda config: most(config.limits.agent)),
    Key(ARCHIVE_BOARD, Takes.TEXT, lambda config: board(config.archive)),
    Key(STATUS_BACKLOG, Takes.COUNT, lambda config: listed_text(config.status.backlog)),
    Key(STATUS_IN_PROGRESS, Takes.COUNT, lambda config: listed_text(config.status.in_progress)),
    Key(STATUS_COMPLETED, Takes.COUNT, lambda config: listed_text(config.status.completed)),
    Key(STATUS_REMOVED, Takes.COUNT, lambda config: listed_text(config.status.removed)),
    Key(STATUS_RISKS, Takes.COUNT, lambda config: listed_text(config.status.risks)),
    Key(STATUS_INBOX, Takes.COUNT, lambda config: listed_text(config.status.inbox)),
    Key(STATUS_OUTSIDE, Takes.COUNT, lambda config: listed_text(config.status.outside)),
    Key(WATCH_BUCKETS, Takes.TEXT, lambda config: buckets_text(config.watch)),
    Key(TIME_ZONE, Takes.TEXT, lambda config: config.time.name),
    *(
        Key(name, Takes.TEXT, lambda config, held=held: held(config.tracker))
        for name, held in TRACKER_SETTINGS
    ),
)


def _line(key: Key, config: Config) -> str:
    """The key with the value the configuration holds under it, as the file writes that value."""
    held = key.held(config)
    return f"{key.name} = {NONE if held is None else json.dumps(held)}"


def show_config(config: Config) -> str:
    """Every key of the configuration with its value, one a line."""
    return "".join(f"{_line(key, config)}\n" for key in KEYS)


def _read(takes: Takes, text: str) -> Value:
    """The value the text names, by what its key takes.

    A text that names no such value stays a text, which the configuration refuses naming the
    key.
    """
    match takes:
        case Takes.TRUTH:
            return _TRUTHS.get(text, text)
        case Takes.COUNT:
            return int(text) if _WHOLE.fullmatch(text) else text
        case Takes.TEXT:
            return text
        case _ as unreachable:
            assert_never(unreachable)


def _key_named(name: str) -> Key:
    """The key of that dotted name; raises ConfigError naming it when there is no such key."""
    for key in KEYS:
        if key.name == name:
            return key
    raise ConfigError(f"{name} is no key of the configuration")


def with_setting(settings: Settings, name: str, text: str) -> Settings:
    """The settings with the key of that name set to the value the text names, the others kept.

    Raises ConfigError naming the key when the configuration has no such key or the key does
    not take the value, and naming both keys when the set turns the development on with the
    commits off.
    """
    key = _key_named(name)
    refusal = none_refusal(name, text)
    if refusal is not None:
        raise ConfigError(refusal)
    table, _, inside = name.partition(".")
    after = {**settings, table: {**settings.get(table, {}), inside: _read(key.takes, text)}}
    make_config(settings_text(after))
    return after


def set_setting(
    name: str, text: str, load_settings: LoadSettings, save_settings: SaveSettings
) -> SettingSet:
    """Set the key of that name to the value the text names among the settings of the record.

    Raises ConfigError as with_setting does; nothing is saved then.
    """
    key = _key_named(name)
    after = with_setting(load_settings(), name, text)
    config = make_config(settings_text(after))
    save_settings(after)
    written = Written(
        f"set {_line(key, config)}\n", f"chore: set {name} in the record", also=(CONFIG,)
    )
    return SettingSet(written, config)


def without_setting(settings: Settings, name: str) -> Settings:
    """The settings without the key of that name, so it reads as its default; the others kept.

    A table left with no key is left out. Raises ConfigError naming the key when the
    configuration has no such key.
    """
    _key_named(name)
    table, _, inside = name.partition(".")
    kept = {held: value for held, value in settings.get(table, {}).items() if held != inside}
    others = {held: keys for held, keys in settings.items() if held != table}
    return {**others, table: kept} if kept else others


def unset_setting(
    name: str, load_settings: LoadSettings, save_settings: SaveSettings
) -> SettingSet:
    """Take the key of that name back to its default among the settings of the record.

    A key with no default is then none. Raises ConfigError as without_setting does; nothing is
    saved then.
    """
    key = _key_named(name)
    after = without_setting(load_settings(), name)
    config = make_config(settings_text(after))
    save_settings(after)
    written = Written(
        f"unset {_line(key, config)}\n", f"chore: unset {name} in the record", also=(CONFIG,)
    )
    return SettingSet(written, config)
