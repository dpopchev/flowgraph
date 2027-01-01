"""The text of a config.toml: every key of the configuration, the unset ones commented out.

The one template of the file: fgraph init, fgraph config set and fgraph config unset write the
settings through it. A key that is set is written with its value under the line saying what it
is for; every other is its default, commented out under that line, and `none` for a key with no
default. A table header is a comment while no key of its table is set.
"""

from collections.abc import Mapping

import tomli_w

from flowgraph.record.config_file import ConfigFile

# The words of a key with no default.
_UNSET = "; none until set with fgraph config set"

# What each key is for, by its dotted name; a key of the configuration with no line here is a gap.
PURPOSE: Mapping[str, str] = {
    "git.commit": "Commit each write of the record; the development needs it.",
    "development.enabled": "Turn the development on: a branch and a worktree per work item.",
    "development.parallel": f"The most work items started at once{_UNSET}.",
    "development.merge": "How a landing merges: merge-commit, squash, fast-forward, pull-request.",
    "development.gate": f"The command line a landing runs before main moves{_UNSET}.",
    "development.driver": "Who drives the development: developer or agent.",
    "development.mode": "Where a work item is developed: branch, or trunk (one started item).",
    "development.branch_max": f"The age, as 1d, a branch passes before status says so{_UNSET}.",
    "development.approver": "Who approves a landing: agent, or developer (fgraph land --approved).",
    "development.test_paths": "The paths of the tests, separated by commas, a Task's red takes.",
    "development.shared_paths": "The paths two started items may both name, separated by commas.",
    "development.lint": f"The command a completion runs, a Task's files in {{files}}{_UNSET}.",
    "about.regions": "The folders of the repository fgraph about reads, separated by commas.",
    "about.exclude": f"The paths about and shortfall leave out, separated by commas{_UNSET}.",
    "delivery.push": "Push main once a landing is whole.",
    "delivery.bump": f"The command line a release runs, with {{version}}, before it tags{_UNSET}.",
    "delivery.install": f"The command line a landing and a release end by running{_UNSET}.",
    "delivery.install_at": "When the install runs: landing-and-release, or release alone.",
    "delivery.main": "How the remote main takes main: push, or pull-request (fgraph record push).",
    "delivery.approver": "Who approves a release: agent, or developer (fgraph release --approved).",
    "delivery.tag": "Tag main with its version at feature-close, close, or never (none).",
    "limits.started": "The most work items started at once, or all: 3 when left out.",
    "limits.agent": f"The most work items an agent holds{_UNSET}.",
    "archive.board": f"The path of the .board/ of board 1 the record points at{_UNSET}.",
    "status.backlog": "How many lines status lists of the backlog, or all.",
    "status.in-progress": "How many lines status lists of the in-progress bucket, or all.",
    "status.completed": "How many lines status lists of the completed bucket, or all.",
    "status.removed": "How many lines status lists of the removed bucket, or all.",
    "status.risks": "How many lines status lists of the open risks, or all.",
    "status.inbox": "How many lines status lists of the notes of the inbox, or all.",
    "status.outside": "How many lines status lists of the outside items in progress, or all.",
    "watch.buckets": "The buckets a frame of watch shows, separated by commas.",
    "tracker.name": f"The tracker the record mirrors its items in: azure-devops{_UNSET}.",
    "tracker.approver": "Who pushes to the tracker: agent, or developer (fgraph tracker push).",
    "tracker.type-feature": f"The type of the counterpart of a Feature{_UNSET}.",
    "tracker.type-story": f"The type of the counterpart of a Story{_UNSET}.",
    "tracker.type-bug": f"The type of the counterpart of a Bug{_UNSET}.",
    "tracker.type-spike": f"The type of the counterpart of a Spike{_UNSET}.",
    "tracker.type-upkeep": f"The type of the counterpart of an Upkeep{_UNSET}.",
    "tracker.type-risk": f"The type of the counterpart of a Risk{_UNSET}.",
    "tracker.state-backlog": f"The state of the counterpart of an item in backlog{_UNSET}.",
    "tracker.state-in-progress": f"The state of the counterpart of an item in-progress{_UNSET}.",
    "tracker.state-completed": f"The state of the counterpart of a completed item{_UNSET}.",
    "tracker.state-removed": f"The state of the counterpart of a removed item{_UNSET}.",
    "tracker.state-backlog-also": f"Further states read as backlog, by commas{_UNSET}.",
    "tracker.state-in-progress-also": f"Further states read as in progress, by commas{_UNSET}.",
    "tracker.state-completed-also": f"Further states read as completed, by commas{_UNSET}.",
    "tracker.state-removed-also": f"Further states read as removed, by commas{_UNSET}.",
    "tracker.tag-feature": f"The tag of the counterpart of a Feature{_UNSET}.",
    "tracker.tag-story": f"The tag of the counterpart of a Story{_UNSET}.",
    "tracker.tag-bug": f"The tag of the counterpart of a Bug{_UNSET}.",
    "tracker.tag-spike": f"The tag of the counterpart of a Spike{_UNSET}.",
    "tracker.tag-upkeep": f"The tag of the counterpart of an Upkeep{_UNSET}.",
    "tracker.tag-risk": f"The tag of the counterpart of a Risk{_UNSET}.",
    "tracker.tag-blocked": "The tag a blocked counterpart carries.",
    "tracker.tag-new": "The tag an item of the tracker carries to be listed as new.",
    "tracker.area": f"The area path every counterpart is put in{_UNSET}.",
    "tracker.iteration": f"The iteration path every counterpart is put in{_UNSET}.",
    "tracker.organization": f"The organization of Azure DevOps of the counterparts{_UNSET}.",
    "tracker.project": f"The project of that organization the counterparts are in{_UNSET}.",
    "tracker.token-file": f"The file the token of the tracker is read from{_UNSET}.",
    "tracker.resolution-text": "What a pull does with an edited text: record, tracker or ask.",
    "tracker.team": f"The Azure DevOps team whose board shows the counterparts{_UNSET}.",
    "time.zone": f"The IANA zone every time is shown in, as Europe/Sofia{_UNSET}.",
}


def _line(key: str, value: object) -> str:
    """The line `key = value` as TOML writes it, `none` for a value of none."""
    return f"{key} = none" if value is None else tomli_w.dumps({key: value}).rstrip("\n")


def _table(name: str, defaults: Mapping[str, object], held: Mapping[str, object]) -> str:
    """The block of one table: its header, then each key under its purpose, set or commented."""
    lines = [f"[{name}]" if held else f"# [{name}]"]
    for key, default in defaults.items():
        lines.append(f"# {PURPOSE[f'{name}.{key}']}")
        lines.append(_line(key, held[key]) if key in held else f"# {_line(key, default)}")
    lines.extend(_line(key, value) for key, value in held.items() if key not in defaults)
    return "\n".join(lines) + "\n"


def settings_text(settings: Mapping[str, Mapping[str, object]]) -> str:
    """The text of the config.toml that writes the settings, every key of the configuration.

    A key or table the configuration does not have is written after the known ones, uncommented
    and with no line of purpose, so that reading the text back refuses it by name.
    """
    defaults = ConfigFile().model_dump(mode="json", by_alias=True)
    blocks = [_table(name, keys, settings.get(name, {})) for name, keys in defaults.items()]
    blocks.extend(
        tomli_w.dumps({name: held}) for name, held in settings.items() if name not in defaults
    )
    return "\n".join(blocks)
