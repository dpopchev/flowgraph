"""fgraph record push: the shell that carries the commits of the record by a record-pull-request.

The parts are in flowgraph.command.record_pull_request; this checks the run may take them, on
main, under delivery.main = "pull-request" with a tracker set, and says what they did.
"""

from pathlib import Path

from flowgraph.command.record_pull_request import COMMAND, carried_lines, carry
from flowgraph.development.commit import OpenGit, Said
from flowgraph.development.git_command import GitError
from flowgraph.development.on_main import check_on_main
from flowgraph.record import Config, ConfigError, Now
from flowgraph.record.config_key import DELIVERY_MAIN, TRACKER_NAME
from flowgraph.record.layers import Approver, MainTakes
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import OpenTracker

# What it says under the approver developer, which S-0337 builds.
NOT_YET = (
    f"[WARN] not implemented yet: {COMMAND} under development.approver = developer"
    " -- nothing is pushed\n"
)


def _check_asked(config: Config) -> None:
    """Check the configuration asks for a record-pull-request: main takes pull requests alone and
    a tracker is set. Raises ConfigError naming the key to set, with the command that sets it."""
    if config.delivery.main is not MainTakes.PULL_REQUEST:
        raise ConfigError(
            f"{COMMAND} carries the record by a pull request where main takes pull requests"
            f' alone: {DELIVERY_MAIN} is "{config.delivery.main.value}" -- run fgraph config set'
            f" {DELIVERY_MAIN} {MainTakes.PULL_REQUEST.value}"
        )
    if config.tracker.name is None:
        raise ConfigError(f"no tracker is set: set {TRACKER_NAME} with fgraph config set")


def record_push_said(
    record: Path, open_git: OpenGit, config: Config, open_tracker: OpenTracker, now: Now, wait: Wait
) -> Said:
    """Carry the commits of the record main holds beyond its remote; the line that says how.

    Refused before anything is fetched: off main, raising NotOnMainError as fgraph tracker push
    does; under delivery.main = "push" or with no tracker, raising ConfigError naming the key; a
    record in no git work tree, raising GitError. Under the approver developer it warns that it is
    not implemented yet and pushes nothing. Raises as carry does, OutsideRecordError among them
    for a commit outside the record, after the fetch and before anything is pushed.
    """
    check_on_main(COMMAND, "runs", record, open_git)
    _check_asked(config)
    work_tree = open_git(record)
    if work_tree is None:
        raise GitError(f"{COMMAND} carries the commits of a record git keeps: {record} is in none")
    if config.development.approver is Approver.DEVELOPER:
        return Said("", NOT_YET)
    return Said(carried_lines(carry(work_tree, record, config, open_tracker, now, wait)))
