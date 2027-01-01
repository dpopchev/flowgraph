"""What a config.toml refused says: the key, dotted, its value as written and what it takes.

Split from `flowgraph.record.config`, which builds the configuration and raises with this text.
"""

import json
from enum import Enum

from pydantic import ValidationError

from flowgraph.record.config_file import Resolution, TrackerName
from flowgraph.record.layers import Approver, Driver, InstallAt, Merge, Mode, TagAt
from flowgraph.record.listing import TAKES
from flowgraph.record.time_zone import TAKES as TIME_TAKES

# What a count takes, whether its value is no whole number or one below 1.
_COUNT = "a whole number of 1 or more"

# What a gate takes, whether its value is no text or a blank one.
_COMMAND = "a command line"


def _one_of(words: type[Enum]) -> str:
    """What a key of words takes: each word of the enum, the last after an `or`."""
    named = [str(word.value) for word in words]
    if len(named) == 1:
        return named[0]
    return f"{', '.join(named[:-1])} or {named[-1]}"


# What the value of a key takes, by the type of the error pydantic reports of it.
_TAKES = {
    "bool_type": "true or false",
    "model_type": "a table",
    "int_type": _COUNT,
    "greater_than_equal": _COUNT,
    "string_type": _COMMAND,
    "string_pattern_mismatch": _COMMAND,
}

# What a key of words takes, by the dotted key: pydantic reports each as an `enum` error.
_WORDS = {
    "development.merge": _one_of(Merge),
    "development.driver": _one_of(Driver),
    "development.mode": _one_of(Mode),
    "delivery.tag": _one_of(TagAt),
    "delivery.install_at": _one_of(InstallAt),
    "development.approver": _one_of(Approver),
    "delivery.approver": _one_of(Approver),
    "tracker.name": _one_of(TrackerName),
    "tracker.approver": _one_of(Approver),
    "tracker.resolution-text": _one_of(Resolution),
}

# What the archive board takes, whether its value is no text or a blank one.
_PATH = "a path"

# What the tracker keys take, whether their value is no text or a blank one.
_TYPE = "a type name"
_STATE = "a state name"
_STATES = "state names separated by commas"
_TAG = "a tag"
_AREA = "an area path"
_ITERATION = "an iteration path"
_ORGANIZATION = "an organization name"
_PROJECT = "a project name"
_TEAM = "a team name"

# What the test paths take, whether its value is no text or a blank one.
_PATHS = "paths separated by commas"

# What a key takes whatever the type of its error, by the dotted key; it wins over _TAKES.
_TAKES_BY_KEY = {
    "archive.board": _PATH,
    "about.regions": "folders of the repository root separated by commas",
    "about.exclude": "paths from the repository root separated by commas",
    "development.test_paths": _PATHS,
    "development.shared_paths": _PATHS,
    "development.branch_max": "a whole number of days of 1 or more, as 1d",
    "delivery.bump": "a command line that holds {version}",
    "tracker.type-feature": _TYPE,
    "tracker.type-story": _TYPE,
    "tracker.type-bug": _TYPE,
    "tracker.type-spike": _TYPE,
    "tracker.type-upkeep": _TYPE,
    "tracker.type-risk": _TYPE,
    "tracker.state-backlog": _STATE,
    "tracker.state-in-progress": _STATE,
    "tracker.state-completed": _STATE,
    "tracker.state-removed": _STATE,
    "tracker.state-backlog-also": _STATES,
    "tracker.state-in-progress-also": _STATES,
    "tracker.state-completed-also": _STATES,
    "tracker.state-removed-also": _STATES,
    "tracker.tag-feature": _TAG,
    "tracker.tag-story": _TAG,
    "tracker.tag-bug": _TAG,
    "tracker.tag-spike": _TAG,
    "tracker.tag-upkeep": _TAG,
    "tracker.tag-risk": _TAG,
    "tracker.tag-blocked": _TAG,
    "tracker.tag-new": _TAG,
    "tracker.area": _AREA,
    "tracker.iteration": _ITERATION,
    "tracker.organization": _ORGANIZATION,
    "tracker.project": _PROJECT,
    "tracker.token-file": _PATH,
    "tracker.team": _TEAM,
    **TAKES,
    **TIME_TAKES,
}


def refusal(error: ValidationError) -> str:
    """What the first error of a file refused says: its key, dotted, and why it is refused."""
    first = error.errors()[0]
    key = ".".join(str(part) for part in first["loc"])
    if first["type"] == "extra_forbidden":
        return f"{key} is no {'table' if len(first['loc']) == 1 else 'key'} of the configuration"
    written = json.dumps(first["input"], default=str)
    if key in _TAKES_BY_KEY:
        takes = _TAKES_BY_KEY[key]
    else:
        takes = _WORDS.get(key) if first["type"] == "enum" else _TAKES.get(first["type"])
    return f"{key} is {written}: {first['msg'] if takes is None else f'it takes {takes}'}"
