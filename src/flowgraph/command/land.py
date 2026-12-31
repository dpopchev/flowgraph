"""The landing of a work item: its branch merged into main, the item completed at that merge.

`fgraph land` takes the git steps a developer ran by hand: the branch merged into main, the
complete of the work item at the commit main is then on with the commit of the record, then the
worktree and the branch removed. After the line of the landing it says the When and the Then of
the criterion to run on main at that commit, the expected of a Bug, nothing for a Spike. It is
part of the development: a record whose configuration leaves the development off has no landing.

`[development] merge` of the configuration says how it merges (`flowgraph.development.way`).
Each way holds the merge uncommitted first, to complete the work item as the branch has it
before main moves. Through a pull request the merge held is dropped once checked and the branch
is pushed, with nothing written; run again once main holds the branch, the landing completes.

`[development] gate` names one command a landing runs while that merge is held, once the work
item is checked to complete: a gate that fails drops the merge, so main is where it was.
`[delivery] install` ends a landing: its command is run once the work item is completed
(`flowgraph.command.land_install`), before the last push of main, so that push carries what a
pass keeps; under `delivery.install_at` release only a tagged landing installs. A failing
install undoes nothing.

`[delivery] push` pushes main to the branch it tracks twice: right after the merge, before anything
of the record is written, and again as the last step of the landing, to carry the write that
completes the work item. A first push that fails leaves the work item started and merged, and
`fgraph land` run again takes it up; a last push that fails leaves the landing as it is, its lines
kept and the status 2, since history is never undone. A main that tracks no branch of a remote is
refused before the merge, with nothing merged. `[delivery] tag` at feature-close tags main between
the two, after the first push and before anything of the record is written, when the landing
completes a Feature, and at close a work item that stands alone too: the tag of the landing
(`flowgraph.development.release`), on the commit of the merge, pushed under `[delivery] push`. A tag
or its push that fails leaves the work item started and merged, as the first push does, and `fgraph
land` run again takes it up.

`[delivery] main = "pull-request"` is checked before anything is merged
(`flowgraph.command.land_record`): another merge than a pull request, a record with no tracker
and, under `[delivery] push`, a commit of main outside the record are refused. Main is then
pushed at neither step: under `[delivery] push` the landing ends, after the install, with the
record carried to the remote main by one record-pull-request, then the tag of the landing made
on the head of main; a carry left open or refused makes none and names fgraph release.
"""

from dataclasses import replace
from functools import partial
from pathlib import Path

from flowgraph.command import land_governed, land_pull, land_record, land_remote
from flowgraph.command.land_checks import (
    Landing,
    branch_to_land,
    check_completes,
    check_lands,
    check_not_closed,
    tag_asked,
    tag_made,
    without_branch,
)
from flowgraph.command.land_install import installed_at_end, tagged_then_installed
from flowgraph.command.react import react
from flowgraph.criterion import Decision, run_line
from flowgraph.development import delivery
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import OpenGit, Said, branch_started, commit_written
from flowgraph.development.gate import RunGate, check_gate
from flowgraph.development.git_command import GitError, MergeConflictError
from flowgraph.development.land_behind import check_holds_main
from flowgraph.development.land_clean import check_checkout_clean
from flowgraph.development.way import LandError, make_way, merged_by, removed_by
from flowgraph.item.commands import parse_work_item_id_of_any_kind
from flowgraph.item.moves import complete_item
from flowgraph.record import (
    DEVELOPMENT_ENABLED,
    DEVELOPMENT_MODE,
    GIT_COMMIT,
    Config,
    Mode,
    Now,
)
from flowgraph.status.watch import Wait
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.tracker.port import OpenTracker
from flowgraph.work_item import work_item_id_text


def _no_wait(seconds: float) -> None:
    """Return at once: a landing waits for nothing unless the caller gives it a wait."""


def land_item(
    item: str,
    message: str | None,
    store: Store,
    now: Now,
    record: Path,
    open_git: OpenGit,
    config: Config,
    run_gate: RunGate,
    decision: Decision | None = None,
    *,
    open_tracker: OpenTracker | None = None,
    wait: Wait = _no_wait,
) -> Said:
    """Land the started work item of that id on main, by the merge of the configuration.

    The message words the commit a merge-commit or a squash makes. A Spike lands with the
    decision that answers its hypothesis, and its yes or no. The gate of the configuration, when
    it names one, is run through run_gate at the top of the work tree while the merge is held.
    Raises
    WorkItemIdError when the text is the id of no kind of work item, LandError when the
    development is off in the configuration, naming the fgraph config set that turns it on and,
    with the commits off, the one that turns them on first, or the mode is trunk, which makes no
    branch to land, when the merge
    makes a commit and no message is given or makes none and one is, when the work item is
    completed or removed on main (CompletedAlreadyError, RemovedAlreadyError, said before its
    branch is looked for), when the record is outside
    a git work tree, when the work tree is not on main, when the push of the delivery is on and
    main tracks no branch of a remote, when the work item has no branch or
    several, when `flowgraph.command.land_record` refuses a landing under the delivery main
    pull-request, when the checkout holds a change not committed or when a fast-forward finds a
    commit on main that the branch lacks, the refusal of
    the complete when a Task of it is not completed or its decision is missing, GateError when
    the gate exits with another status than 0, and GitError when git refuses a step. Nothing is
    merged unless main is moved; a step refused after it says how far the landing came. A record
    git ignores is completed with no commit of the record. The last work item of a started
    Feature completes the Feature in that commit of the record, named after the landing. Any
    other starts the next work item of the Feature in that commit, named after the landing too,
    and its branch is checked out at it, in a worktree of its own, once the landing is whole.
    With the push of the delivery on, main is pushed to the branch it tracks right after the
    merge, before anything of the record is written: a push git refuses leaves the work item
    started and merged, and says so; `fgraph land` run again takes it up at the commit main is on.
    Main is pushed again as the last step, to carry the write that completes the work item: that
    push refused leaves the landing whole, keeps its lines and says main is not pushed, exit 2. With
    the tag of the delivery at feature-close, a landing that completes a Feature tags main, and at
    close one of a work item that stands alone does too, between the two pushes, before anything of
    the record is written, the tag pushed under the push of the delivery: a tag or its push refused
    leaves the work item started and merged, as the first push does, and says so; a push of main
    refused makes no tag. After the line of the landing it says the run line of the criterion, the
    When and the Then or the expected of a Bug, and nothing for a Spike. Through a pull request,
    while main lacks the branch, the merge held is checked and dropped, the branch is pushed to the
    remote main tracks and the pull request to open is named, with nothing merged, written or
    removed; with the tracker set and open_tracker given, the pull request is opened in it
    (`flowgraph.command.land_pull`), and a pull request open there, read before any merge, is said
    with nothing merged or pushed; one merged there catches main up with the remote it tracks (the
    remote main merged into it, a fast-forward when it can be one, a conflict exiting 2 naming the
    git command) and completes the work item at the short sha of its merge commit, checked to
    complete and with no gate run, refused when main does not hold it. Run once main holds the
    branch, it lands as one taken up.
    The install of the delivery, when it names one, is run through run_gate before the last push of
    main, once the work item is completed and its worktree removed: its line ends the output, a
    failure leaves the landing whole, status 2 and a warning. Under the delivery main
    pull-request main is pushed at neither step, and under the push of the delivery the landing
    ends, after the install, with the line of its record carried by a record-pull-request
    (`flowgraph.command.land_record`); a carry refused there leaves the landing whole with the
    status 2 and an error line, as a failed install does. The tag of the landing waits for that
    carry (`tagged_after_carry`); under `delivery.install_at` release the install follows a tag.
    """
    item_id = parse_work_item_id_of_any_kind(item, HELD_KINDS)
    text = work_item_id_text(item_id)
    if not config.development.enabled:
        commits = "" if config.git.commit else f"fgraph config set {GIT_COMMIT} true, then "
        turn_on = f"run {commits}fgraph config set {DEVELOPMENT_ENABLED} true"
        raise LandError(f"{text} cannot land: the development is off -- {turn_on}")
    if config.development.mode is Mode.TRUNK:
        raise LandError(
            f"{text} cannot land: {DEVELOPMENT_MODE} = trunk makes no branch to land"
            f" -- complete it with fgraph complete {text} --commit SHA"
        )
    way = make_way(text, config.development.merge, message)
    work_tree = open_git(record)
    if work_tree is None:
        raise LandError(f"{text} cannot land: {record} is not inside a git work tree")
    on = work_tree.current_branch()
    if on != MAIN:
        raise LandError(f"{text} lands on {MAIN}: {work_tree.path} is on {on or 'no branch'}")
    check_not_closed(item_id, store)
    carrier = land_record.carrier(text, config, open_tracker)
    if config.delivery.push:
        delivery.check_main_tracked(text, work_tree)
    branch = branch_to_land(text, work_tree.find_branches(f"wi/{text}-*"))
    check_checkout_clean(text, record, open_git)
    if carrier is not None and config.delivery.push:
        land_record.check_judged(text, work_tree, record)
    changed = land_governed.changed_by(branch, work_tree, open_git)
    landing = Landing(store, now, work_tree)
    tracked = land_pull.tracked(item_id, landing, config, open_tracker)
    pull = land_pull.found(branch, tracked)
    waits = land_pull.waiting(text, pull, tracked is not None and tracked.approves)
    if waits is not None:
        return Said(waits)
    sha = land_pull.merged_at(text, pull, work_tree)
    opened = ""
    if sha is not None:
        check_completes(item_id, decision, landing)
    else:
        check_holds_main(text, branch, record, config, work_tree)
        completes = partial(check_completes, item_id, decision, landing)
        passes = partial(check_gate, text, config.development.gate, work_tree.path, run_gate)
        try:
            sha = merged_by(way, text, branch, work_tree, partial(check_lands, completes, passes))
        except MergeConflictError as conflict:
            raise GitError(f"{text} cannot land: {conflict}") from conflict
        if sha is None:
            opened, pull = land_pull.requested(text, branch, landing, tracked, pull, now, wait)
            sha = land_pull.merged_at(text, pull, work_tree)
            if sha is None:
                return Said(opened)
    run = run_line(store.load_work_item(item_id).criterion)
    pushes = config.delivery.push and carrier is None
    at_merge = delivery.pushed_at_merge(text, sha, work_tree) if pushes else ""
    tags = tag_asked(item_id, decision, landing, config)
    after_carry = tags and carrier is not None and config.delivery.push
    if tags and not after_carry:
        at_merge += tag_made(item_id, sha, landing, config)
    written = react(complete_item(text, sha, store, now, config, decision), store, now, config)
    # The branch of the next work item is made last, once the landing is whole.
    unbranched = replace(written, branch=None)
    try:
        commit_written(unbranched, store, record, lambda _: work_tree, config)
    except GitError as error:
        raise GitError(f"{error} -- {text} is merged at {sha}, complete it there") from error
    try:
        removed_by(way, work_tree, branch)
    except GitError as error:
        landed = f"{text} is landed at {sha}, its worktree and its branch are not removed"
        raise GitError(f"{error} -- {landed}{without_branch(written.branch)}") from error
    # What the complete says after the line of the work item: the Feature completed with it,
    # or the next work item of the Feature, started or not.
    _, _, with_it = written.out.partition("\n")
    governed = land_governed.governed_lines(changed, text, store)
    said = f"landed {text} at {sha}\n{run}{governed}{with_it}"
    if written.branch is not None:
        said += branch_started(written.branch, work_tree)
    cut = land_remote.cut(way, text, branch, pull, work_tree)
    tagged_at = sha if tags and not after_carry else None
    installed = installed_at_end(text, tagged_at, landing, run_gate, record, config)
    installed = replace(installed, warning=cut.warning + installed.warning)
    out = opened + said + cut.out + at_merge + installed.out
    if pushes:
        try:
            delivery.pushed(text, sha, work_tree)
        except GitError as error:
            warning = f"{installed.warning}fgraph: error: {error}\n"
            return replace(installed, out=out, warning=warning, status=max(installed.status, 2))
    if carrier is None or not config.delivery.push:
        return replace(installed, out=out)
    held = (record, config, carrier, now, wait)
    carried, on_remote = land_record.carried_at_end(text, sha, work_tree, *held)
    after = (item_id, sha, after_carry, on_remote, landing)
    tagged = tagged_then_installed(*after, run_gate, record, config)
    status = max(installed.status, carried.status, tagged.status)
    warning = installed.warning + carried.warning + tagged.warning
    return Said(out + carried.out + tagged.out, warning, status)
